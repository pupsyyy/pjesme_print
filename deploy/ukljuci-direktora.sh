#!/usr/bin/env bash
# Jednom, kao root na poslužitelju: instalira print-deploy i dopusti Direktoru (korisnik agent) samo tu naredbu.
# Stranicu ne dira i ništa ne objavljuje. Ponovno pokretanje instalira noviju print-deploy.
# Isključivanje: sudo rm /etc/sudoers.d/print-deploy
set -euo pipefail
APP=/opt/pjesme_print
CILJ=/usr/local/sbin/print-deploy
PRAVILO=/etc/sudoers.d/print-deploy
[ "$(id -u)" = 0 ] || { echo "Pokreni sa sudo." >&2; exit 1; }
id agent >/dev/null || { echo "Na ovom stroju nema korisnika agent. Je li ovo VPS A?" >&2; exit 1; }
[ "$(stat -c %u "$APP/.git")" = 0 ] || { echo "$APP nije rootov; ništa nisam promijenio." >&2; exit 1; }

NOVO=$(mktemp -d)
trap 'rm -rf "$NOVO"' EXIT
git -C "$APP" show refs/remotes/origin/main:deploy/print-deploy > "$NOVO/naredba"
bash -n "$NOVO/naredba"
# prazni navodnici: bez ijednog argumenta, pa --dopusti-compose ostaje samo Josipu
echo 'agent ALL=(root) NOPASSWD: /usr/local/sbin/print-deploy ""' > "$NOVO/pravilo"
visudo -cqf "$NOVO/pravilo"
install -o root -g root -m 755 "$NOVO/naredba" "$CILJ"
install -o root -g root -m 440 "$NOVO/pravilo" "$PRAVILO"
visudo -cq
echo "UKLJUČENO: Direktor smije pokrenuti samo: sudo -n $CILJ"
