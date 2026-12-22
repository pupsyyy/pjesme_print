"""Datum izrade dokumenta desno gore na svakom ispisu pjesama.

Ispis: PDF iz baze (pjesma, odabrane pjesme, popis za misu), PDF iz
konvertera (klasični i kompaktni) i Word. Ponovni uvoz ispisa ne smije
datum pročitati kao dio pjesme."""

import io
import json

import pdfplumber
import pytest
from docx import Document

import chord_extract
import chord_render
import datum_ispisa
import pdf_to_word
import pdf_writer
from test_songdb import _song_v1, _song_v2

DATUM = "22. 12. 2026."


def _datumi(pdf_bytes):
    """Za svaku stranicu: (tekst sitnih znakova u gornjem rubu, x zadnjeg znaka, širina)."""
    out = []
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages:
            ch = [c for c in page.chars if datum_ispisa.je_oznaka(c["size"], c["top"])]
            out.append(("".join(c["text"] for c in ch), max((c["x1"] for c in ch), default=0),
                        float(page.width)))
    return out


def _desno_gore(pdf_bytes, datum=DATUM):
    stranice = _datumi(pdf_bytes)
    return stranice and all(t.replace(" ", "") == datum.replace(" ", "") and x > w * 0.8
                            for t, x, w in stranice)


def test_hrvatska_slova_u_zaglavlju():
    tekst = "22. 12. 2026. · sv. Ćiril i Metod · Đurđevdan · čšž"
    pdf = chord_render.render_pdf([_song_v2()], datum=tekst)
    assert _datumi(pdf)[0][0].replace(" ", "") == tekst.replace(" ", "")
    assert chord_extract.extract(pdf)["songs"] == chord_extract.extract(chord_render.render_pdf([_song_v2()]))["songs"]


def test_danas_hrvatski_oblik():
    d = datum_ispisa.danas()
    dan, mj, god, prazno = d.split(".")
    assert prazno == "" and 1 <= int(dan) <= 31 and 1 <= int(mj) <= 12 and len(god.strip()) == 4


def test_baza_pdf_ima_datum_na_svakoj_stranici():
    pdf = chord_render.render_pdf([_song_v2(), _song_v1()], datum=DATUM)
    assert len(_datumi(pdf)) == 2 and _desno_gore(pdf)
    assert _datumi(chord_render.render_pdf([_song_v2()])) == [("", 0, _datumi(pdf)[0][2])]


def test_baza_ponovni_uvoz_ispisa_daje_istu_pjesmu():
    for song in (_song_v2(), _song_v1()):
        bez = chord_extract.extract(chord_render.render_pdf([song]))["songs"]
        sa = chord_extract.extract(chord_render.render_pdf([song], datum=DATUM))["songs"]
        assert sa == bez


SONGS = [{"title": "Radujte se narodi", "key": "Key: A", "subtitle": "", "pjesmarica": [],
          "notes": [], "sections": [["Verse 1", ["Radujte se narodi kad čujete glas,",
                                                  "Isus nam se rodi u ovaj čas."]],
                                    ["Chorus", ["Slava Bogu na visini"]]]},
         {"title": "Kraljice neba", "key": "", "subtitle": "", "pjesmarica": [],
          "notes": [], "sections": [[None, ["Kraljice neba, raduj se"]]]}]


@pytest.mark.parametrize("margin", [0.5, 2.0])
def test_konverter_pdf_klasicni_i_ponovni_uvoz(tmp_path, margin):
    st = pdf_to_word._style({"layout": "klasicno", "margin_cm": margin, "datum": DATUM})
    pdf = pdf_writer.build_pdf(SONGS, st)
    assert _desno_gore(pdf)
    bez = pdf_writer.build_pdf(SONGS, {**st, "datum": None})
    for ime, data in (("sa.pdf", pdf), ("bez.pdf", bez)):
        (tmp_path / ime).write_bytes(data)
    assert pdf_to_word.parse_pdf(str(tmp_path / "sa.pdf")) == pdf_to_word.parse_pdf(str(tmp_path / "bez.pdf"))


def test_konverter_pdf_kompaktni_s_zigom():
    st = pdf_to_word._style({"layout": "kompaktno", "datum": DATUM, "watermark": True})
    assert _desno_gore(pdf_writer.build_pdf_compact(SONGS, st))


@pytest.mark.parametrize("builder", [pdf_to_word.build_docx, pdf_to_word.build_docx_compact])
def test_word_datum_u_zaglavlju(builder):
    doc = builder(SONGS, {"datum": DATUM, "watermark": True})
    buf = io.BytesIO()
    doc.save(buf)
    doc = Document(io.BytesIO(buf.getvalue()))
    par = doc.sections[0].header.paragraphs[0]
    assert par.text == DATUM and par.alignment == 2        # WD_ALIGN_PARAGRAPH.RIGHT
    assert all(DATUM not in p.text for p in doc.paragraphs)  # nije u tekstu pjesama
    assert pdf_to_word.build_docx(SONGS).sections[0].header.is_linked_to_previous  # bez datuma: bez zaglavlja


# ── Web: svaki izvoz nosi današnji datum ──────────────────────────────────────

@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "web.db"))
    monkeypatch.delenv("DB_PASSWORD", raising=False)
    monkeypatch.delenv("API_TOKEN", raising=False)
    monkeypatch.setattr(datum_ispisa, "tekst_ispisa", lambda d=None: DATUM)
    from app import app
    app.config["TESTING"] = True
    return app.test_client()


@pytest.mark.parametrize("layout", ["kompaktno", "klasicno"])
def test_web_konverter_pdf_i_word(client, layout):
    body = {"filename": "Misa", "options": {"layout": layout},
            "songs": [{"title": "T", "key": "", "subtitle": "", "pjesmarica": "",
                       "body": "Verse 1\nstvarni tekst"}]}
    r = client.post("/export/pdf", data=json.dumps(body), content_type="application/json")
    assert r.status_code == 200 and _desno_gore(r.data)
    r = client.post("/export/docx", data=json.dumps(body), content_type="application/json")
    assert r.status_code == 200
    assert Document(io.BytesIO(r.data)).sections[0].header.paragraphs[0].text == DATUM


def test_web_baza_pjesma_odabrane_i_popis_za_misu(client):
    client.post("/db/import", data={"file": (io.BytesIO(chord_render.render_pdf([_song_v2()])), "p.pdf")},
                content_type="multipart/form-data")
    sid = client.get("/db/songs").get_json()["items"][0]["id"]
    assert _desno_gore(client.get(f"/db/songs/{sid}/pdf").data)
    assert _desno_gore(client.get(f"/db/songs/{sid}/pdf?transpose=2").data)
    r = client.post("/db/pdf", json={"ids": [sid]})
    assert r.status_code == 200 and _desno_gore(r.data)
    slid = client.post("/db/setlists", json={"title": "Misa", "date": "2026-12-24"}).get_json()["setlist"]["id"]
    client.post(f"/db/setlists/{slid}/items", json={"song_id": sid, "part": "Ulazna"})
    r = client.get(f"/db/setlists/{slid}/pdf")
    assert r.status_code == 200 and len(_datumi(r.data)) == 2 and _desno_gore(r.data)
    # ispis iz baze, ponovno uvezen, prepozna se kao ista pjesma (bez duplikata)
    client.post("/db/import", data={"file": (io.BytesIO(client.get(f"/db/songs/{sid}/pdf").data), "p2.pdf")},
                content_type="multipart/form-data")
    assert len(client.get("/db/songs").get_json()["items"]) == 1
