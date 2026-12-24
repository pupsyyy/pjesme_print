"""deploy/print-deploy na pravom gitu, s lažnim dockerom i curlom (bez roota i bez poslužitelja)."""

import json
import os
import subprocess
from pathlib import Path

import pytest

SKRIPTA = Path(__file__).resolve().parent.parent / "deploy" / "print-deploy"

# Stanje lažnog Dockera: slike su {ime: id}, "radi" je id slike koja se vrti; id slike = verzija koda.
# Kao na VPS-u A: slika nestane čim joj gradnja uzme zadnje ime, i dok se kontejner iz nje još vrti.
DOCKER = r'''#!/usr/bin/env python3
import json, os, sys
S = os.environ["LAZNO"]; d = json.load(open(S)); a = sys.argv[1:]
d["pozivi"].append(" ".join(a)[:120])
def kraj(kod=0, tekst=None):
    json.dump(d, open(S, "w"))
    if tekst is not None: print(tekst)
    sys.exit(kod)
IME = "pjesme_print-pjesme"
if a[0] == "compose":
    a = a[5:]
    if a[0] == "build":
        if d.get("pad") == "build": kraj(1)
        d["slike"][IME] = open("VERSION").read().strip(); kraj()
    if a[0] == "up":
        d["radi"] = d["slike"][IME]; kraj()
    if a[0] == "exec":
        if "make_backup" in a[-1]:
            kraj(1) if d.get("pad") == "kopija" else kraj(0, "2026-12-24_080000")
        kraj(0, 3 if d.get("pad") == "pjesme" and d["radi"] == "2" else 10)
if a[0] == "inspect": kraj(0, d["radi"] if ".Image}}" in a[2] and "Config" not in a[2] else IME)
if a[0] == "image": kraj(0, d["slike"][a[-1]]) if a[-1] in d["slike"] else kraj(1)
if a[0] == "tag":
    izvor = d["slike"].get(a[1], a[1])
    if izvor not in d["slike"].values(): print("No such image: " + a[1], file=sys.stderr); kraj(1)
    d["slike"][a[2]] = izvor; kraj()
if a[0] == "rmi": kraj()
kraj(9)
'''
CURL = r'''#!/usr/bin/env python3
import json, os, sys
d = json.load(open(os.environ["LAZNO"]))
if sys.argv[-1].endswith("/health"):
    if d.get("pad") == "health" and d["radi"] == "2": sys.exit(22)
    print(json.dumps({"status": "ok", "version": d["radi"]}))
'''


def git(mapa, *a):
    r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=mapa, capture_output=True,
                       text=True, check=True)
    return r.stdout.strip()


class Posluzitelj:
    def __init__(self, tmp):
        self.izvor, self.app, self.bin = tmp / "izvor", tmp / "app", tmp / "bin"
        self.izvor.mkdir()
        self.bin.mkdir()
        git(self.izvor, "init", "-q", "-b", "main")
        (self.izvor / ".gitignore").write_text("data/\n.env\n")
        (self.izvor / "docker-compose.yml").write_text("services: {}\n")
        self.objavi("1")
        git(tmp, "clone", "-q", str(self.izvor), str(self.app))
        (self.app / "data").mkdir()
        (self.app / ".env").write_text("DB_PASSWORD=tajna\n")
        for p in (self.app, self.app / ".git", self.app / "docker-compose.yml"):
            p.chmod(p.stat().st_mode & ~0o022)
        self.stanje = tmp / "docker.json"
        self.postavi(radi="1", slike={"pjesme_print-pjesme": "1"}, pozivi=[])
        for ime, kod in (("docker", DOCKER), ("curl", CURL), ("id", "#!/bin/sh\necho 0\n"), ("sleep", "#!/bin/sh\n")):
            (self.bin / ime).write_text(kod)
            (self.bin / ime).chmod(0o755)
        tekst = SKRIPTA.read_text()
        for staro, novo in (("\nPATH=", f"\nPATH={self.bin}:"), ("APP=/opt/pjesme_print", f"APP={self.app}"),
                            ("BRAVA=/run/lock/print-deploy.lock", f"BRAVA={tmp}/brava"), ("CEKAJ=90", "CEKAJ=2"),
                            ('stat -c %u "$p")" = 0', f'stat -c %u "$p")" = {os.getuid()}')):
            assert tekst.count(staro) == 1, staro
            tekst = tekst.replace(staro, novo)
        self.skripta = tmp / "print-deploy"
        self.skripta.write_text(tekst)

    def objavi(self, verzija, **datoteke):
        (self.izvor / "VERSION").write_text(verzija + "\n")
        for ime, sadrzaj in datoteke.items():
            (self.izvor / {"compose": "docker-compose.yml", "env": ".env"}[ime]).write_text(sadrzaj)
        git(self.izvor, "add", "-A", "-f")
        git(self.izvor, "commit", "-q", "--allow-empty", "-m", verzija)

    def postavi(self, **s):
        d = json.loads(self.stanje.read_text()) if self.stanje.exists() else {}
        self.stanje.write_text(json.dumps({**d, **s}))

    def docker(self):
        return json.loads(self.stanje.read_text())

    def pokreni(self, *a):
        return subprocess.run(["bash", str(self.skripta), *a], capture_output=True, text=True, timeout=60,
                              env={**os.environ, "LAZNO": str(self.stanje)})

    def netaknuto(self):
        return (self.docker()["radi"] == "1" and (self.app / "VERSION").read_text() == "1\n"
                and self.docker()["slike"]["pjesme_print-pjesme"] == "1"
                and git(self.app, "status", "--porcelain") == ""
                and (self.app / ".env").read_text() == "DB_PASSWORD=tajna\n")


@pytest.fixture
def p(tmp_path):
    return Posluzitelj(tmp_path)


def test_objava(p):
    p.objavi("2")
    r = p.pokreni()
    assert r.returncode == 0, r.stderr
    assert "deploy OK (2," in r.stdout and "2026-12-24_080000" in r.stdout
    d = p.docker()
    assert d["radi"] == "2" and d["slike"]["pjesme_print-prije:latest"] == "1"
    # druga objava iste verzije ne radi ništa
    p.postavi(pozivi=[])
    r = p.pokreni()
    assert r.returncode == 0 and "Već je na zadnjoj verziji" in r.stdout and p.docker()["pozivi"] == []


@pytest.mark.parametrize("pad", ["build", "kopija", "health", "pjesme"])
def test_greska_vraca_staro(p, pad):
    p.objavi("2")
    p.postavi(pad=pad)
    r = p.pokreni()
    assert r.returncode == 1 and "Vraćeno: 1" in r.stderr, r.stderr
    assert p.netaknuto()
    # nakon popravka ista naredba prolazi
    p.postavi(pad="")
    assert p.pokreni().returncode == 0


def test_promjenu_composea_pusta_samo_josip(p):
    p.objavi("2", compose="services: {x: {volumes: ['/:/host']}}\n")
    r = p.pokreni()
    assert r.returncode == 2 and "docker-compose.yml" in r.stderr and p.netaknuto()
    assert p.pokreni("--dopusti-compose").returncode == 0


def test_odbija_env_iz_repozitorija(p):
    p.objavi("2", env="DB_PASSWORD=tudja\n")
    r = p.pokreni()
    assert r.returncode == 2 and p.netaknuto()


def test_odbija_lokalne_izmjene_tudji_argument_i_tudje_pravo_pisanja(p):
    p.objavi("2")
    assert p.pokreni("main").returncode == 2
    p.app.chmod(0o777)
    assert p.pokreni().returncode == 2
    p.app.chmod(0o755)
    assert p.netaknuto()
    (p.app / "VERSION").write_text("rucno\n")
    r = p.pokreni()
    assert r.returncode == 2 and "VERSION" in r.stderr and (p.app / "VERSION").read_text() == "rucno\n"


def test_odbija_prepisanu_povijest(p):
    git(p.izvor, "commit", "-q", "--amend", "-m", "druga povijest", "--date", "2020-01-01T00:00:00")
    p.objavi("2")
    r = p.pokreni()
    assert r.returncode == 2 and p.netaknuto()


def test_odbija_skrivenu_izmjenu_composea(p):
    git(p.app, "update-index", "--assume-unchanged", "docker-compose.yml")
    (p.app / "docker-compose.yml").write_text("services: {x: {volumes: ['/:/host']}}\n")
    p.objavi("2")
    r = p.pokreni()
    assert r.returncode == 2 and "izmijenjen" in r.stderr and p.docker()["radi"] == "1"
