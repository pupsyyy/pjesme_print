#!/usr/bin/env python3
"""
Datum izrade dokumenta u gornjem desnom kutu svake ispisane stranice.

Sitno i sivo, u gornjem rubu iznad sadržaja: PDF iz konvertera (klasični i
kompaktni), Word izvoz, PDF iz baze (pjesma, odabrane pjesme, popis za misu).
Uvoz PDF-a (baza i konverter) taj tekst preskače — znakovi manji od 8.5 pt
u gornjih POJAS pt stranice nisu pjesma — pa ponovni uvoz ispisa daje istu
pjesmu kao i prije.
"""

from datetime import datetime

VELICINA = 7.5     # pt
OD_VRHA = 19.0     # osnovna linija datuma, pt od vrha stranice
POJAS = 26.0       # sadržaj stranice počinje najmanje ovoliko od vrha
SIVA = 0.45


def danas():
    """Današnji datum po hrvatskom vremenu, npr. "22. 12. 2026."."""
    try:
        from zoneinfo import ZoneInfo
        now = datetime.now(ZoneInfo("Europe/Zagreb"))
    except Exception:  # noqa: BLE001 — bez baze vremenskih zona: lokalno vrijeme
        now = datetime.now()
    return f"{now.day}. {now.month}. {now.year}."


def nacrtaj(canvas, page_w, page_h, tekst, desni_rub):
    """Reportlab: datum desno gore, poravnat s desnom marginom sadržaja."""
    if not tekst:
        return
    canvas.saveState()
    canvas.setFont("Helvetica", VELICINA)
    canvas.setFillGray(SIVA)
    canvas.drawRightString(page_w - desni_rub, page_h - OD_VRHA, tekst)
    canvas.restoreState()


def je_oznaka(size, od_vrha):
    """Je li znak (veličina, osnovna linija ili vrh od vrha stranice) datum ispisa."""
    return float(size) < 8.5 and float(od_vrha) < POJAS


def bez_oznake(page):
    """pdfplumber stranica bez datuma ispisa (za čitanje teksta pjesme)."""
    return page.filter(lambda o: not (o.get("object_type") == "char"
                                       and je_oznaka(o.get("size", 99), o.get("top", 999))))


def word_zaglavlje(doc, tekst):
    """Word: datum desno u zaglavlju svake stranice (sitno, sivo)."""
    if not tekst:
        return
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Cm, Pt, RGBColor

    for section in doc.sections:
        section.header_distance = Cm(0.4)
        para = section.header.paragraphs[0]
        para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        para.paragraph_format.space_before = Pt(0)
        para.paragraph_format.space_after = Pt(0)
        run = para.add_run(tekst)
        run.font.size = Pt(VELICINA)
        run.font.color.rgb = RGBColor(0x73, 0x73, 0x73)
