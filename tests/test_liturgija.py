"""Katolički liturgijski kalendar (Hrvatska) za zaglavlje ispisa."""

from datetime import date, timedelta

import pytest

import datum_ispisa
import liturgija as L


@pytest.mark.parametrize("godina,uskrs,dosasce", [
    (2024, date(2024, 3, 31), date(2024, 12, 1)), (2025, date(2025, 4, 20), date(2025, 11, 30)),
    (2026, date(2026, 4, 5), date(2026, 11, 29)), (2027, date(2027, 3, 28), date(2027, 11, 28)),
    (2028, date(2028, 4, 16), date(2028, 12, 3)), (2038, date(2038, 4, 25), date(2038, 11, 28)),
])
def test_uskrs_i_dosasce(godina, uskrs, dosasce):
    assert L.uskrs(godina) == uskrs and L.prva_nedjelja_dosasca(godina) == dosasce


@pytest.mark.parametrize("d,ocekivano", [
    ("2026-12-20", "4. nedjelja došašća"),
    ("2026-12-22", "4. tjedan došašća"),
    ("2026-12-25", "Božić – Rođenje Gospodinovo (svetkovina)"),
    ("2026-12-27", "Sveta Obitelj Isusa, Marije i Josipa (blagdan)"),
    ("2026-01-06", "Bogojavljenje – Sveta tri kralja (svetkovina)"),
    ("2026-01-11", "Krštenje Gospodinovo (blagdan)"),
    ("2026-02-15", "6. nedjelja kroz godinu"),
    ("2026-02-18", "Pepelnica"),
    ("2026-03-29", "Cvjetnica – Nedjelja Muke Gospodnje"),
    ("2026-04-05", "Uskrs – Nedjelja Uskrsnuća Gospodinova (svetkovina)"),
    ("2026-05-14", "6. vazmeni tjedan · Uzašašće Gospodinovo – Spasovo (svetkovina)"),
    ("2026-05-24", "Duhovi – Pedesetnica (svetkovina)"),
    ("2026-06-04", "9. tjedan kroz godinu · Tijelovo (svetkovina)"),
    ("2026-06-14", "11. nedjelja kroz godinu"),
    ("2025-07-13", "15. nedjelja kroz godinu · sv. Henrik"),
    ("2025-06-29", "sv. Petar i Pavao (svetkovina)"),
    ("2026-08-15", "19. tjedan kroz godinu · Uznesenje BDM – Velika Gospa (svetkovina)"),
    ("2026-11-22", "Krist Kralj svega stvorenja (svetkovina)"),
    ("2026-02-10", "5. tjedan kroz godinu · bl. Alojzije Stepinac (spomendan)"),
    ("2026-07-05", "14. nedjelja kroz godinu · sv. Ćiril i Metod"),
    ("2026-12-06", "2. nedjelja došašća · sv. Nikola"),
])
def test_opis_dana(d, ocekivano):
    assert L.opis(date.fromisoformat(d)) == ocekivano


def test_premjestene_svetkovine():
    # 8. 12. 2024. je 2. nedjelja došašća -> Bezgrešno začeće u ponedjeljak
    assert L.opis(date(2024, 12, 8)) == "2. nedjelja došašća"
    assert "Bezgrešno začeće BDM (svetkovina, premješteno)" in L.opis(date(2024, 12, 9))
    # 25. 3. 2024. je u Velikom tjednu -> ponedjeljak nakon 2. vazmene nedjelje
    assert L.opis(date(2024, 3, 25)) == "Veliki tjedan"
    assert "Navještenje Gospodinovo (svetkovina, premješteno)" in L.opis(date(2024, 4, 8))


def test_svaki_dan_ima_opis():
    d = date(2024, 1, 1)
    while d < date(2032, 1, 1):
        assert L.opis(d), d
        d += timedelta(days=1)


def test_tekst_ispisa():
    assert datum_ispisa.tekst_ispisa(date(2026, 12, 22)) == "22. 12. 2026. · 4. tjedan došašća"
    assert datum_ispisa.tekst_ispisa().startswith(datum_ispisa.danas())
