#!/usr/bin/env bash
# Jednom, kao root na poslužitelju: instalira print-deploy i dopusti Direktoru (korisnik agent) samo tu naredbu.
# Stranicu ne dira i ništa ne objavljuje. Ponovno pokretanje instalira noviju print-deploy.
# Mapu aplikacije zaključa: agent u njoj smije čitati, ne i pisati. Tko mijenja docker-compose.yml ili .git, kroz
# print-deploy bi dobio puna prava nad poslužiteljem.
# Isključivanje: sudo rm /etc/sudoers.d/print-deploy
set -euo pipefail
APP=/opt/pjesme_print
CILJ=/usr/local/sbin/print-deploy
PRAVILO=/etc/sudoers.d/print-deploy
[ "$(id -u)" = 0 ] || { echo "Pokreni sa sudo." >&2; exit 1; }
id agent >/dev/null || { echo "Na ovom stroju nema korisnika agent. Je li ovo VPS A?" >&2; exit 1; }
[ "$(stat -c %u "$APP/.git")" = 0 ] || { echo "$APP nije rootov; ništa nisam promijenio." >&2; exit 1; }

PRAVA=/root/pjesme_print-prava-$(date +%Y%m%d-%H%M%S).acl
getfacl -R -P -p "$APP" > "$PRAVA"
chmod 600 "$PRAVA"
setfacl -R -P -m u:agent:rX "$APP"
# mapa s ACL-om za nove datoteke: i one agentu samo za čitanje
find "$APP" -type d -exec setfacl -m d:u:agent:rX,d:g::rX,d:o::rX,d:m::rX {} +
chmod -R go-w "$APP"      # uz ACL ovo spušta i masku
echo "Mapa $APP je zaključana. Prijašnja prava vraća: setfacl --restore=$PRAVA"

# Dok je agent smio pisati u .git, mogao je onamo staviti nešto što git pokreće kao root.
SUMNJIVO=$(sed -n 's/^[[:space:]]*\[\([A-Za-z.]*\).*/\1/p' "$APP/.git/config" | grep -vixE 'core|remote|branch|user' || true)
SUMNJIVO+=$(grep -iE 'fsmonitor|sshcommand|hookspath|editor|pager|askpass|gitproxy|uploadpack|vcs|worktree' "$APP/.git/config" || true)
SUMNJIVO+=$(find "$APP/.git/hooks" -type f ! -name '*.sample' 2>/dev/null || true)
[ -z "$SUMNJIVO" ] || { echo "STANI, u $APP/.git ima nešto neočekivano; pošalji sliku ovoga: $SUMNJIVO" >&2; exit 1; }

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
