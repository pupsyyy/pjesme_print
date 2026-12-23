# Deployment na Hostinger VPS

Upute za postavljanje aplikacije **Pjesmarica konverter** (PDF pjesmarica →
uredi → novi PDF ili Word) na Hostinger VPS. Nakon postavljanja aplikacija je
dostupna kroz web preglednik — i s mobitela, gdje se može dodati na početni
zaslon kao aplikacija.

Dovoljan je i najmanji Hostinger plan (KVM 1). Preporučeni OS: **Ubuntu 24.04**
(ili 22.04).

---

## 0. Spajanje na VPS

1. U Hostinger hPanelu otvori **VPS → svoj server** i pronađi IP adresu te
   root lozinku (ili postavi SSH ključ pod *Settings → SSH keys*).
2. Spoji se sa svog računala:

   ```bash
   ssh root@IP-ADRESA
   ```

---

## Opcija A — Docker (preporučeno, najjednostavnije)

> Savjet: kod kreiranja VPS-a u Hostingeru možeš odabrati template
> **"Ubuntu 24.04 with Docker"** — tada preskoči korak 1.

### 1. Instaliraj Docker (ako već nije)

```bash
curl -fsSL https://get.docker.com | sh
```

### 2. Preuzmi aplikaciju

```bash
cd /opt
git clone https://github.com/pupsyyy/pjesme_print.git
cd pjesme_print
```

> Ako je repozitorij privatan, koristi GitHub *personal access token*:
> `git clone https://TOKEN@github.com/pupsyyy/pjesme_print.git`

### 3. Pokreni

```bash
docker compose up -d --build
```

Aplikacija sada radi na serveru, vezana na `127.0.0.1:8010`. Provjera:

```bash
curl -I http://127.0.0.1:8010/health    # mora vratiti HTTP/1.1 200 OK
```

Izvana je dostupna kroz reverse proxy na putanji domene, npr.
**https://josip.cloud/print_pjesme** — vidi
[Više aplikacija na istom serveru](#više-aplikacija-na-istom-serveru).

> Ako nemaš domenu/proxy i želiš izravni pristup na **http://IP:8010/**,
> u `docker-compose.yml` zamijeni `"127.0.0.1:8010:8000"` s `"8010:8000"`
> i otvori port 8010 na firewallu. Ako je 8010 zauzet, promijeni lijevi
> broj porta (npr. `"8020:8000"`).

### Baza pjesama — podaci, lozinka, API token, backup

Baza je jedna SQLite datoteka **`/opt/pjesme_print/data/pjesme.db`**
(montirana u kontejner kao `/app/data`), pa ostaje i kad se kontejner
obnovi. Lozinka za uvoz/brisanje i token za druge aplikacije idu u
datoteku `.env` pored `docker-compose.yml` (nije u gitu):

```bash
cd /opt/pjesme_print
echo "DB_PASSWORD=upisi-svoju-lozinku" > .env
echo "API_TOKEN=$(openssl rand -hex 24)" >> .env
cat .env                       # zapiši token — trebat će drugim aplikacijama
docker compose up -d --build
```

- `DB_PASSWORD` — stranica `/baza` pita lozinku kod prvog uvoza/brisanja
  (pamti se u pregledniku). Čitanje je i dalje otvoreno.
- `API_TOKEN` — druge aplikacije šalju `Authorization: Bearer <token>`.
  Aplikacije na istom serveru mogu ići izravno na `http://127.0.0.1:8010/api/v1/...`.
- Bez ovih varijabli sve radi bez lozinke (u redu ako je cijela stranica
  iza Caddy `basic_auth`).

**Backup** (dok aplikacija radi, sigurno) — baza + mapa s notama:

```bash
docker compose exec pjesme python -c "import sqlite3; s=sqlite3.connect('/app/data/pjesme.db'); d=sqlite3.connect('/app/data/backup.db'); s.backup(d); d.close()"
cp data/backup.db ~/pjesme-$(date +%F).db
tar czf ~/pjesme-note-$(date +%F).tgz -C data note     # note (PDF/slike/MusicXML)
```

ili `curl .../api/v1/export > pjesme.json` (sve pjesme kao JSON).

**Automatski backup**: aplikacija sama jednom dnevno spremi bazu i note u
`/opt/pjesme_print/data/backup/<datum_vrijeme>/` (note kao tvrde poveznice — ne
zauzimaju dodatni prostor) i čuva zadnjih 14 (`BACKUP_KEEP=30` u `.env` za više,
`BACKUP_DISABLE=1` isključuje). To štiti od grešaka (brisanje, krivi uvoz), ne od
kvara diska — za to povremeno u bazi klikni „💾 Backup → ⬇ ZIP" i spremi ga drugdje.

**Vraćanje backupa**:

```bash
cd /opt/pjesme_print
ls data/backup/                                   # odaberi, npr. 2026-10-21_080000
docker compose stop
cp data/pjesme.db data/pjesme-prije-vracanja.db   # za svaki slučaj
rm -f data/pjesme.db-wal data/pjesme.db-shm
cp data/backup/2026-10-21_080000/pjesme.db data/pjesme.db
cp -n data/backup/2026-10-21_080000/note/* data/note/ 2>/dev/null   # obrisane note natrag
docker compose start
```

Jednu pjesmu nije potrebno vraćati iz backupa: kod uređivanja se svaka prethodna
verzija čuva u bazi („✎ Uredi → 🕘 Povijest").

### Popis za misu — link za zbor

Link „🔗 Link za zbor" (`https://print.josip.cloud/p/<tajni-kod>`) radi bez
lozinke baze. Ako je u Caddyju uključen `basic_auth`, `/p/*` mora biti izuzet
(vidi `deploy/print.caddy`: `@protected not path /health /api/v1* /p/*`), inače
će zbor dobiti upit za lozinku. Link ne otkriva ništa osim pjesama iz tog popisa;
„↻ Novi link" poništi stari.

### Prepoznavanje nota iz PDF-a (neobavezno — Audiveris)

Gumb „🔍 Prepoznaj" (PDF/slika nota → MusicXML) postoji samo ako je Docker
slika izgrađena s Audiverisom. Slika je tada ~350 MB veća, a jedno
prepoznavanje traje ≈ pola minute po stranici i treba **~1 GB RAM-a** (radi
jedno po jedno, u pozadini). Uključivanje:

```bash
cd /opt/pjesme_print
echo "WITH_OMR=1" >> .env
docker compose up -d --build     # prvi put preuzme Audiveris (~80 MB) i jezike za tekst
```

Isključivanje: obriši redak `WITH_OMR=1` iz `.env` i ponovo `docker compose up -d --build`.
Provjera: `docker compose exec pjesme ls /opt/audiveris/bin/Audiveris`.
Na serveru s malo RAM-a (2 GB) prepoznavanje može usporiti ostalo dok radi.

### Veličina uvoza (ZIP)

`MAX_UPLOAD_MB` u `docker-compose.yml` (zadano 200) je najveća datoteka koja
se može poslati — i za ZIP s više PDF-ova. Veliki ZIP se obrađuje u jednom
zahtjevu (do 15 min, gunicorn `--timeout 900`); Caddy nema ograničenje.

### Objava nove verzije (print-deploy)

`sudo print-deploy` na poslužitelju objavi zadnju verziju iz `main`: izgradi je dok stara radi, napravi kopiju
baze, zamijeni kontejner i provjeri `/health`, početnu stranicu i broj pjesama. Ako nešto padne, sama vrati staru
verziju. Uspjeh je redak `deploy OK (verzija, commit)`.

Direktor (korisnik `agent`) smije pokrenuti samo tu naredbu, bez argumenata, kad je Josip jednom uključi:

```bash
sudo bash -c 'set -eo pipefail; cd /opt/pjesme_print; git fetch origin +refs/heads/main:refs/remotes/origin/main; git show origin/main:deploy/ukljuci-direktora.sh | bash'
```

- Isključivanje: `sudo rm /etc/sudoers.d/print-deploy`.
- Uključivanje ujedno zaključa mapu: `agent` u njoj smije čitati, ne i pisati. Ispis kaže kako vratiti stara prava.
- Verziju koja mijenja `docker-compose.yml` Direktor ne može objaviti (ta datoteka određuje što kontejner vidi na
  poslužitelju). Pušta je Josip: `sudo print-deploy --dopusti-compose`.
- Promjena same `deploy/print-deploy` vrijedi tek kad Josip ponovi naredbu za uključivanje.

### Korisne naredbe

```bash
docker compose ps               # stanje — mora pisati "Up (healthy)"
docker compose logs -f          # logovi uživo
docker compose restart          # restart
docker compose down             # zaustavi
sudo print-deploy               # objava nove verzije (vidi gore)
```

---

## Opcija B — bez Dockera (venv + systemd + nginx)

### 1. Instaliraj pakete

```bash
apt update
apt install -y python3-venv python3-pip git nginx
```

### 2. Preuzmi aplikaciju i pripremi okruženje

```bash
adduser --system --group --home /opt/pjesme_print pjesme
cd /opt
git clone https://github.com/pupsyyy/pjesme_print.git
cd pjesme_print
python3 -m venv venv
venv/bin/pip install -r requirements.txt
chown -R pjesme:pjesme /opt/pjesme_print
```

### 3. Systemd servis (automatsko pokretanje)

```bash
cp deploy/pjesme.service /etc/systemd/system/pjesme.service
systemctl daemon-reload
systemctl enable --now pjesme
systemctl status pjesme        # provjera — mora pisati "active (running)"
```

### 4. Nginx reverse proxy

```bash
cp deploy/nginx-pjesme.conf /etc/nginx/sites-available/pjesme
# Uredi server_name ako imaš domenu:
nano /etc/nginx/sites-available/pjesme
ln -s /etc/nginx/sites-available/pjesme /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx
```

Aplikacija je sada na **http://IP-ADRESA/**.

### 5. Ažuriranje na novu verziju

```bash
cd /opt/pjesme_print
git pull
venv/bin/pip install -r requirements.txt
systemctl restart pjesme
```

---

## Domena i HTTPS (opcionalno, ali preporučeno)

1. U DNS postavkama domene dodaj **A zapis** koji pokazuje na IP VPS-a
   (npr. `pjesme.mojadomena.com → IP-ADRESA`). Ako je domena kod Hostingera,
   to radiš u hPanelu pod *Domains → DNS*.
2. Instaliraj besplatni Let's Encrypt certifikat:

   **Opcija B (nginx na hostu):**
   ```bash
   apt install -y certbot python3-certbot-nginx
   certbot --nginx -d pjesme.mojadomena.com
   ```
   Certbot sam uređuje nginx konfiguraciju i obnavlja certifikat.

   **Opcija A (Docker):** u `docker-compose.yml` zamijeni `"8010:8000"` s
   `"127.0.0.1:8010:8000"`, zatim instaliraj nginx na host
   (`apt install -y nginx`), postavi ga po koracima B4 i pokreni certbot kao
   gore.

---

## Više aplikacija na istom serveru

Ako na VPS-u već rade druge aplikacije, vrijede dva pravila:

1. **Svaka aplikacija na svom lokalnom portu.** Pjesme zadano koriste
   `127.0.0.1:8010`; prije pokretanja provjeri što je zauzeto
   (`ss -tlnp` ili `docker ps`) i po potrebi promijeni lijevi broj porta
   u `docker-compose.yml`.
2. **Port 80/443 drži zajednički ulaz (Caddy ili nginx), a ne pojedina
   aplikacija.** Svaka aplikacija dobije svoju putanju ili poddomenu.

### Caddy: aplikacija na putanji postojeće domene

Ako portom 80 već upravlja **Caddy**, pjesme dodaš na putanju domene
(npr. `https://josip.cloud/print_pjesme`) s dvije direktive u
`/etc/caddy/Caddyfile` — gotov primjer s napomenama je u
**`deploy/Caddyfile-primjer`**. Nakon izmjene:

```bash
caddy validate --config /etc/caddy/Caddyfile
systemctl reload caddy
```

### Caddy: vlastita poddomena (print.josip.cloud) — preporučeno

Blok za poddomenu drži se u **zasebnoj datoteci** koju glavni Caddyfile samo
uvozi — tako ga tuđe izmjene glavne datoteke ne mogu obrisati (što se već
jednom dogodilo). Gotov predložak s uputama: **`deploy/print.caddy`**.

```bash
cp /opt/pjesme_print/deploy/print.caddy /etc/caddy/print.caddy
echo 'import /etc/caddy/print.caddy' >> /etc/caddy/Caddyfile
caddy validate --config /etc/caddy/Caddyfile && systemctl reload caddy
```

Ako u glavnom Caddyfileu već postoji stari `print.josip.cloud { … }` blok,
obriši ga — smije postojati samo jedan. DNS: A zapis `print → IP servera`;
Caddy sam izdaje i obnavlja HTTPS certifikat.

**Lozinka za aplikaciju** (inače je javna svakome tko zna adresu):

```bash
caddy hash-password          # upiši lozinku; kopiraj ispisani hash ($2a$...)
nano /etc/caddy/print.caddy  # odkomentiraj basic_auth blok i zalijepi hash
caddy validate --config /etc/caddy/Caddyfile && systemctl reload caddy
```

Preglednik pita korisničko ime (`josip`) i lozinku jednom po uređaju;
`/health` ostaje bez lozinke radi nadzora (npr. UptimeRobot), a
`/api/v1/*` (API baze pjesama za druge aplikacije) štiti `API_TOKEN`.

### Nginx: putanja ili portal s loginom

Za nginx je gotov `location /pjesme/` primjer u komentaru na dnu
`deploy/nginx-pjesme.conf`. Zajednički login za sve aplikacije
najjednostavnije dodaš nginx *basic authom* (`auth_basic` + `htpasswd`)
na razini cijelog server bloka (u Caddyju: `basic_auth` direktiva).

---

## Firewall

Ako koristiš Hostingerov firewall (hPanel → VPS → *Firewall*) ili `ufw`,
otvori portove:

| Port | Namjena |
|------|---------|
| 22   | SSH     |
| 80   | HTTP (Caddy/nginx) |
| 443  | HTTPS   |
| 8010 | samo ako želiš izravni pristup aplikaciji bez proxyja |

```bash
ufw allow 22 && ufw allow 80 && ufw allow 443
ufw enable
```

---

## Rješavanje problema

- **Stranica se ne otvara** — provjeri da servis radi:
  `docker compose ps` / `systemctl status pjesme`, pa firewall (gore).
- **413 Request Entity Too Large** — povećaj `client_max_body_size` u nginx
  konfiguraciji i/ili `MAX_UPLOAD_MB` (environment varijabla aplikacije).
- **Konverzija traje dugo / timeout** — veliki PDF-ovi mogu trajati; timeout
  je postavljen na 300 s u gunicornu i nginxu. Po potrebi povećaj oboje.
- **Logovi** — Docker: `docker compose logs -f`;
  systemd: `journalctl -u pjesme -f`.
- **Poddomena javlja „ne može uspostaviti sigurnu vezu"** — Caddy nema blok
  za nju: provjeri da `/etc/caddy/Caddyfile` sadrži
  `import /etc/caddy/print.caddy`, da `dig +short print.josip.cloud` vraća IP
  servera, pa pogledaj `journalctl -u caddy -n 30`.
- **Vidi se stara verzija nakon deploya** — na početnom zaslonu (i na
  `/health`) piše verzija; ako nije nova, deploy nije prošao:
  `docker compose ps` (mora biti *Up (healthy)*) i `docker compose logs`.
- **`docker compose ps` pokazuje *unhealthy*** — aplikacija ne odgovara na
  `/health`: `docker compose logs`, pa `docker compose restart`.
