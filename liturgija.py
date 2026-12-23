#!/usr/bin/env python3
"""
Katolički liturgijski kalendar (rimski obred, Hrvatska) za zadani datum.

Bez interneta: pomični dani računaju se od Uskrsa (gregorijanski računski
postupak), nepomični iz općeg rimskog kalendara s hrvatskim vlastitim
slavljima (bl. Alojzije Stepinac, sv. Leopold Mandić, sv. Ćiril i Metod 5. 7.,
sv. Marko Križevčanin, sv. Nikola Tavelić…). U Hrvatskoj se Bogojavljenje
slavi 6. 1., a Uzašašće i Tijelovo u četvrtak.

dan(d) -> {"vrijeme", "tjedan" (npr. "4. nedjelja došašća" ili
"15. tjedan kroz godinu"), "slavlje" (npr. "Božić"), "stupanj"
("svetkovina" | "blagdan" | "spomendan" | ""), "svetac"} i opis(d) — kratki
redak za zaglavlje ispisa.
"""

from datetime import date, timedelta

S, F, M, m = "svetkovina", "blagdan", "spomendan", ""   # m = neobvezni spomendan

# (mjesec, dan) -> (naziv, stupanj)
NEPOMICNI = {
    (1, 1): ("Sveta Bogorodica Marija", S),
    (1, 2): ("sv. Bazilije Veliki i Grgur Nazijanski", M),
    (1, 3): ("Presveto Ime Isusovo", m),
    (1, 6): ("Bogojavljenje – Sveta tri kralja", S),
    (1, 7): ("sv. Rajmund Penjafortski", m),
    (1, 13): ("sv. Hilarije", m),
    (1, 17): ("sv. Antun, opat", M),
    (1, 20): ("sv. Fabijan i sv. Sebastijan", m),
    (1, 21): ("sv. Agneza", M),
    (1, 22): ("sv. Vinko, đakon", m),
    (1, 24): ("sv. Franjo Saleški", M),
    (1, 25): ("Obraćenje sv. Pavla", F),
    (1, 26): ("sv. Timotej i Tit", M),
    (1, 27): ("sv. Anđela Merici", m),
    (1, 28): ("sv. Toma Akvinski", M),
    (1, 31): ("sv. Ivan Bosco", M),
    (2, 2): ("Prikazanje Gospodinovo – Svijećnica", F),
    (2, 3): ("sv. Blaž", m),
    (2, 5): ("sv. Agata", M),
    (2, 6): ("sv. Pavao Miki i drugovi", M),
    (2, 8): ("sv. Jeronim Emilijani; sv. Jozefina Bakhita", m),
    (2, 10): ("bl. Alojzije Stepinac", M),
    (2, 11): ("Gospa Lurdska", m),
    (2, 14): ("sv. Valentin", m),
    (2, 17): ("Sedmorica svetih utemeljitelja servita", m),
    (2, 21): ("sv. Petar Damiani", m),
    (2, 22): ("Katedra sv. Petra", F),
    (2, 23): ("sv. Polikarp", M),
    (2, 27): ("sv. Grgur Narečki", m),
    (3, 4): ("sv. Kazimir", m),
    (3, 7): ("sv. Perpetua i Felicita", M),
    (3, 8): ("sv. Ivan od Boga", m),
    (3, 9): ("sv. Franciska Rimska", m),
    (3, 17): ("sv. Patrik", m),
    (3, 18): ("sv. Ćiril Jeruzalemski", m),
    (3, 19): ("sv. Josip, zaručnik BDM", S),
    (3, 23): ("sv. Turibije", m),
    (3, 25): ("Navještenje Gospodinovo", S),
    (4, 2): ("sv. Franjo Paulski", m),
    (4, 4): ("sv. Izidor", m),
    (4, 5): ("sv. Vinko Ferrer", m),
    (4, 7): ("sv. Ivan Krstitelj de la Salle", M),
    (4, 11): ("sv. Stanislav", M),
    (4, 13): ("sv. Martin I.", m),
    (4, 21): ("sv. Anzelmo", m),
    (4, 23): ("sv. Juraj", m),
    (4, 24): ("sv. Fidel Sigmarinški", m),
    (4, 25): ("sv. Marko, evanđelist", F),
    (4, 28): ("sv. Petar Chanel; sv. Ljudevit Grignion", m),
    (4, 29): ("sv. Katarina Sijenska", M),
    (4, 30): ("sv. Pio V.", m),
    (5, 1): ("sv. Josip Radnik", m),
    (5, 2): ("sv. Atanazije", M),
    (5, 3): ("sv. Filip i Jakov, apostoli", F),
    (5, 10): ("bl. Ivan Merz", m),
    (5, 12): ("sv. Leopold Bogdan Mandić", M),
    (5, 13): ("Gospa Fatimska", m),
    (5, 14): ("sv. Matija, apostol", F),
    (5, 18): ("sv. Ivan I.", m),
    (5, 20): ("sv. Bernardin Sijenski", m),
    (5, 21): ("sv. Kristofor Magallanes i drugovi", m),
    (5, 22): ("sv. Rita", m),
    (5, 25): ("sv. Beda; sv. Grgur VII.; sv. Marija Magdalena Pazzi", m),
    (5, 26): ("sv. Filip Neri", M),
    (5, 27): ("sv. Augustin Canterburyjski", m),
    (5, 29): ("sv. Pavao VI.", m),
    (5, 31): ("Pohod Blažene Djevice Marije", F),
    (6, 1): ("sv. Justin", M),
    (6, 2): ("sv. Marcelin i Petar", m),
    (6, 3): ("sv. Karlo Lwanga i drugovi", M),
    (6, 5): ("sv. Bonifacije", M),
    (6, 6): ("sv. Norbert", m),
    (6, 9): ("sv. Efrem", m),
    (6, 11): ("sv. Barnaba", M),
    (6, 13): ("sv. Antun Padovanski", M),
    (6, 19): ("sv. Romuald", m),
    (6, 21): ("sv. Alojzije Gonzaga", M),
    (6, 22): ("sv. Paulin Nolanski; sv. Ivan Fisher i Toma More", m),
    (6, 24): ("Rođenje sv. Ivana Krstitelja", S),
    (6, 27): ("sv. Ćiril Aleksandrijski", m),
    (6, 28): ("sv. Irenej", M),
    (6, 29): ("sv. Petar i Pavao", S),
    (6, 30): ("Prvi mučenici Rimske Crkve", m),
    (7, 3): ("sv. Toma, apostol", F),
    (7, 4): ("sv. Elizabeta Portugalska", m),
    (7, 5): ("sv. Ćiril i Metod", F),
    (7, 6): ("sv. Marija Goretti", m),
    (7, 9): ("sv. Augustin Zhao Rong i drugovi", m),
    (7, 11): ("sv. Benedikt, zaštitnik Europe", F),
    (7, 13): ("sv. Henrik", m),
    (7, 14): ("sv. Kamilo de Lellis", m),
    (7, 15): ("sv. Bonaventura", M),
    (7, 16): ("Gospa Karmelska", m),
    (7, 20): ("sv. Apolinar", m),
    (7, 21): ("sv. Lovro Brindiški", m),
    (7, 22): ("sv. Marija Magdalena", F),
    (7, 23): ("sv. Brigita, zaštitnica Europe", F),
    (7, 24): ("sv. Šarbel Makhluf", m),
    (7, 25): ("sv. Jakov, apostol", F),
    (7, 26): ("sv. Joakim i Ana", M),
    (7, 29): ("sv. Marta, Marija i Lazar", M),
    (7, 30): ("sv. Petar Krizolog", m),
    (7, 31): ("sv. Ignacije Lojolski", M),
    (8, 1): ("sv. Alfonz Marija Liguori", M),
    (8, 2): ("sv. Euzebije Vercelski; sv. Petar Julijan Eymard", m),
    (8, 3): ("bl. Augustin Kažotić", m),
    (8, 4): ("sv. Ivan Marija Vianney", M),
    (8, 5): ("Gospa Snježna", m),
    (8, 6): ("Preobraženje Gospodinovo", F),
    (8, 7): ("sv. Siksto II. i drugovi; sv. Kajetan", m),
    (8, 8): ("sv. Dominik", M),
    (8, 9): ("sv. Terezija Benedikta od Križa, zaštitnica Europe", F),
    (8, 10): ("sv. Lovro, đakon", F),
    (8, 11): ("sv. Klara", M),
    (8, 12): ("sv. Ivana Franciska de Chantal", m),
    (8, 13): ("sv. Poncijan i Hipolit", m),
    (8, 14): ("sv. Maksimilijan Kolbe", M),
    (8, 15): ("Uznesenje BDM – Velika Gospa", S),
    (8, 16): ("sv. Stjepan Ugarski; sv. Rok", m),
    (8, 19): ("sv. Ivan Eudes", m),
    (8, 20): ("sv. Bernard", M),
    (8, 21): ("sv. Pio X.", M),
    (8, 22): ("Blažena Djevica Marija Kraljica", M),
    (8, 23): ("sv. Ruža Limska", m),
    (8, 24): ("sv. Bartolomej, apostol", F),
    (8, 25): ("sv. Ljudevit; sv. Josip Kalasancijski", m),
    (8, 27): ("sv. Monika", M),
    (8, 28): ("sv. Augustin", M),
    (8, 29): ("Mučeništvo sv. Ivana Krstitelja", M),
    (9, 3): ("sv. Grgur Veliki", M),
    (9, 7): ("sv. Marko Križevčanin", M),
    (9, 8): ("Rođenje BDM – Mala Gospa", F),
    (9, 9): ("sv. Petar Claver", m),
    (9, 12): ("Presveto Ime Marijino", m),
    (9, 13): ("sv. Ivan Zlatousti", M),
    (9, 14): ("Uzvišenje svetoga Križa", F),
    (9, 15): ("Blažena Djevica Marija Žalosna", M),
    (9, 16): ("sv. Kornelije i Ciprijan", M),
    (9, 17): ("sv. Robert Bellarmino; sv. Hildegarda", m),
    (9, 19): ("sv. Januarije", m),
    (9, 20): ("sv. Andrija Kim Taegon i drugovi", M),
    (9, 21): ("sv. Matej, apostol i evanđelist", F),
    (9, 23): ("sv. Pio iz Pietrelcine", M),
    (9, 26): ("sv. Kuzma i Damjan", m),
    (9, 27): ("sv. Vinko Paulski", M),
    (9, 28): ("sv. Vjenceslav; sv. Lovro Ruiz i drugovi", m),
    (9, 29): ("sv. Mihael, Gabrijel i Rafael, arkanđeli", F),
    (9, 30): ("sv. Jeronim", M),
    (10, 1): ("sv. Terezija od Djeteta Isusa", M),
    (10, 2): ("Sveti anđeli čuvari", M),
    (10, 4): ("sv. Franjo Asiški", M),
    (10, 5): ("sv. Faustina Kowalska", m),
    (10, 6): ("sv. Bruno", m),
    (10, 7): ("Gospa od Krunice", M),
    (10, 9): ("sv. Dionizije i drugovi; sv. Ivan Leonardi", m),
    (10, 11): ("sv. Ivan XXIII.", m),
    (10, 14): ("sv. Kalist I.", m),
    (10, 15): ("sv. Terezija Avilska", M),
    (10, 16): ("sv. Hedviga; sv. Margareta Marija Alacoque", m),
    (10, 17): ("sv. Ignacije Antiohijski", M),
    (10, 18): ("sv. Luka, evanđelist", F),
    (10, 19): ("sv. Ivan de Brébeuf, Izak Jogues i drugovi; sv. Pavao od Križa", m),
    (10, 22): ("sv. Ivan Pavao II.", m),
    (10, 23): ("sv. Ivan Kapistran", m),
    (10, 24): ("sv. Antun Marija Claret", m),
    (10, 28): ("sv. Šimun i Juda, apostoli", F),
    (11, 1): ("Svi sveti", S),
    (11, 2): ("Dušni dan – Spomen svih vjernih mrtvih", ""),
    (11, 3): ("sv. Martin de Porres", m),
    (11, 4): ("sv. Karlo Boromejski", M),
    (11, 9): ("Posveta Lateranske bazilike", F),
    (11, 10): ("sv. Lav Veliki", M),
    (11, 11): ("sv. Martin, biskup", M),
    (11, 12): ("sv. Jozafat", M),
    (11, 14): ("sv. Nikola Tavelić", M),
    (11, 15): ("sv. Albert Veliki", m),
    (11, 16): ("sv. Margareta Škotska; sv. Gertruda", m),
    (11, 17): ("sv. Elizabeta Ugarska", M),
    (11, 18): ("Posveta bazilika sv. Petra i Pavla", m),
    (11, 21): ("Prikazanje BDM – Gospa od Zdravlja", M),
    (11, 22): ("sv. Cecilija", M),
    (11, 23): ("sv. Klement I.; sv. Kolumban", m),
    (11, 24): ("sv. Andrija Dung-Lac i drugovi", M),
    (11, 25): ("sv. Katarina Aleksandrijska", m),
    (11, 30): ("sv. Andrija, apostol", F),
    (12, 3): ("sv. Franjo Ksaverski", M),
    (12, 4): ("sv. Ivan Damaščanski", m),
    (12, 6): ("sv. Nikola", m),
    (12, 7): ("sv. Ambrozije", M),
    (12, 8): ("Bezgrešno začeće BDM", S),
    (12, 9): ("sv. Ivan Diego", m),
    (12, 10): ("Gospa Loretska", m),
    (12, 11): ("sv. Damaz I.", m),
    (12, 12): ("Gospa Guadalupska", m),
    (12, 13): ("sv. Lucija", M),
    (12, 14): ("sv. Ivan od Križa", M),
    (12, 21): ("sv. Petar Kanizije", m),
    (12, 23): ("sv. Ivan Kentijski", m),
    (12, 24): ("Badnjak", ""),
    (12, 25): ("Božić – Rođenje Gospodinovo", S),
    (12, 26): ("sv. Stjepan, prvomučenik", F),
    (12, 27): ("sv. Ivan, apostol i evanđelist", F),
    (12, 28): ("Nevina dječica", F),
    (12, 29): ("sv. Toma Becket", m),
    (12, 31): ("sv. Silvestar I.", m),
}

# Slavlja Gospodinova: u nedjelju kroz godinu (i božićnu) slave se umjesto nedjelje.
GOSPODINOVA = {(2, 2), (8, 6), (9, 14), (11, 9)}


def uskrs(godina):
    """Datum Uskrsa (gregorijanski kalendar, anonimni algoritam)."""
    a = godina % 19
    b, c = divmod(godina, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    mm = (a + 11 * h + 22 * l_) // 451
    mjesec, dan_ = divmod(h + l_ - 7 * mm + 114, 31)
    return date(godina, mjesec, dan_ + 1)


def prva_nedjelja_dosasca(godina):
    """Četvrta nedjelja prije Božića (27. 11. – 3. 12.)."""
    bozic = date(godina, 12, 25)
    zadnja = bozic - timedelta(days=(bozic.weekday() + 1) % 7 or 7)   # nedjelja prije Božića
    return zadnja - timedelta(weeks=3)


def krstenje(godina):
    """Krštenje Gospodinovo: nedjelja nakon Bogojavljenja (6. 1.)."""
    d = date(godina, 1, 7)
    return d + timedelta(days=(6 - d.weekday()) % 7)


def _nedjelja(d):
    return d.weekday() == 6


def _premjestene(godina):
    """Svetkovine koje padnu na povlaštene dane premjeste se (datum -> (naziv, stupanj))."""
    out = {}
    e = uskrs(godina)
    cvjetnica = e - timedelta(days=7)
    bijela = e + timedelta(days=7)
    for (mj, dn) in ((3, 19), (3, 25)):
        d = date(godina, mj, dn)
        naziv, st = NEPOMICNI[(mj, dn)]
        if cvjetnica <= d <= bijela:            # Veliki tjedan ili uskrsna osmina
            nd = (cvjetnica - timedelta(days=1)) if (mj, dn) == (3, 19) \
                else bijela + timedelta(days=1)
        elif _nedjelja(d) and d < cvjetnica and d >= e - timedelta(days=46):
            nd = d + timedelta(days=1)          # korizmena nedjelja -> ponedjeljak
        else:
            continue
        out[d] = None
        out[nd] = (naziv, st)
    d = date(godina, 12, 8)
    if _nedjelja(d):                             # nedjelja došašća -> ponedjeljak
        out[d] = None
        out[d + timedelta(days=1)] = NEPOMICNI[(12, 8)]
    return out


def _redni(n):
    return f"{n}."


def dan(d):
    """Liturgijski dan za datum d (vidi opis modula)."""
    g = d.year
    e = uskrs(g)
    pepelnica = e - timedelta(days=46)
    duhovi = e + timedelta(days=49)
    dosasce = prva_nedjelja_dosasca(g)
    krst = krstenje(g)
    ned = _nedjelja(d)
    slavlje, stupanj, tjedan, vrijeme = "", "", "", ""

    # ── vrijeme i tjedan ──
    if d >= dosasce and d < date(g, 12, 25):
        vrijeme = "došašće"
        n = (d - dosasce).days // 7 + 1
        tjedan = f"{_redni(n)} nedjelja došašća" if ned else f"{_redni(n)} tjedan došašća"
    elif d >= date(g, 12, 25) or d <= krst:
        vrijeme = "božićno vrijeme"
        tjedan = "2. nedjelja po Božiću" if ned and d.month == 1 and 2 <= d.day <= 5 \
            else "božićno vrijeme"
    elif d < pepelnica:
        vrijeme = "vrijeme kroz godinu"
        n = (d - krst).days // 7 + 1
        tjedan = f"{_redni(n)} {'nedjelja' if ned else 'tjedan'} kroz godinu"
    elif d < e - timedelta(days=7):
        vrijeme = "korizma"
        n = (d - (pepelnica + timedelta(days=4))).days // 7 + 1
        if n < 1:
            tjedan = "nakon Pepelnice"
        else:
            tjedan = f"{_redni(n)} korizmena nedjelja" if ned else f"{_redni(n)} korizmeni tjedan"
    elif d < e:
        vrijeme, tjedan = "Veliki tjedan", "Veliki tjedan"
    elif d <= duhovi:
        vrijeme = "vazmeno vrijeme"
        n = (d - e).days // 7 + 1
        if n == 1 and not ned:
            tjedan = "uskrsna osmina"
        else:
            tjedan = f"{_redni(n)} vazmena nedjelja" if ned else f"{_redni(n)} vazmeni tjedan"
    else:
        vrijeme = "vrijeme kroz godinu"
        nedjelja = d - timedelta(days=(d.weekday() + 1) % 7)
        n = 34 - (dosasce - nedjelja).days // 7 + 1
        tjedan = f"{_redni(n)} {'nedjelja' if ned else 'tjedan'} kroz godinu"

    # ── pomični dani ──
    pomicni = {
        pepelnica: ("Pepelnica", ""),
        e - timedelta(days=7): ("Cvjetnica – Nedjelja Muke Gospodnje", ""),
        e - timedelta(days=3): ("Veliki četvrtak", ""),
        e - timedelta(days=2): ("Veliki petak", ""),
        e - timedelta(days=1): ("Velika subota", ""),
        e: ("Uskrs – Nedjelja Uskrsnuća Gospodinova", S),
        e + timedelta(days=1): ("Uskrsni ponedjeljak", ""),
        e + timedelta(days=7): ("Nedjelja Božanskog milosrđa", ""),
        e + timedelta(days=39): ("Uzašašće Gospodinovo – Spasovo", S),
        duhovi: ("Duhovi – Pedesetnica", S),
        duhovi + timedelta(days=1): ("Blažena Djevica Marija, Majka Crkve", M),
        duhovi + timedelta(days=7): ("Presveto Trojstvo", S),
        duhovi + timedelta(days=11): ("Tijelovo", S),
        duhovi + timedelta(days=19): ("Presveto Srce Isusovo", S),
        duhovi + timedelta(days=20): ("Bezgrešno Srce Marijino", M),
        dosasce - timedelta(days=7): ("Krist Kralj svega stvorenja", S),
        krst: ("Krštenje Gospodinovo", F),
    }
    # Sveta Obitelj: nedjelja u božićnoj osmini, inače 30. 12.
    for dd in range(26, 32):
        if _nedjelja(date(g, 12, dd)):
            pomicni[date(g, 12, dd)] = ("Sveta Obitelj Isusa, Marije i Josipa", F)
            break
    else:
        pomicni[date(g, 12, 30)] = ("Sveta Obitelj Isusa, Marije i Josipa", F)

    svetac = ""
    nepomicno = NEPOMICNI.get((d.month, d.day))
    prem = _premjestene(g)
    premjesteno = bool(prem.get(d))              # svetkovina prenesena na ovaj dan
    if d in prem:
        nepomicno = prem[d]

    if d in pomicni:
        slavlje, stupanj = pomicni[d]
        if stupanj == M and nepomicno and nepomicno[1] not in (S, F):
            svetac = nepomicno[0]                # npr. Marija Majka Crkve i spomendan dana
        premjesteno = False
    elif nepomicno:
        naziv, st = nepomicno
        povlasten = (
            vrijeme in ("Veliki tjedan",) or tjedan == "uskrsna osmina" or d == pepelnica
            or (vrijeme == "došašće" and d.day >= 17)
            or (vrijeme == "korizma" and st in (M, m))
        )
        if ned:
            jaka = vrijeme in ("došašće", "korizma", "vazmeno vrijeme")
            if st == S and not jaka:
                slavlje, stupanj = naziv, st
            elif (d.month, d.day) in GOSPODINOVA or (d.month, d.day) == (11, 2):
                slavlje, stupanj = naziv, st
            else:
                svetac = naziv
        elif povlasten and st != S:
            svetac = naziv
        else:
            slavlje, stupanj = naziv, st
    return {"datum": d, "vrijeme": vrijeme, "tjedan": tjedan, "slavlje": slavlje,
            "stupanj": stupanj, "svetac": svetac, "premjesteno": premjesteno}


def opis(d):
    """Kratki redak za zaglavlje: tjedan/nedjelja · slavlje (stupanj) · svetac."""
    x = dan(d)
    dijelovi = []
    zamijenjena = x["slavlje"] and _nedjelja(d) and x["stupanj"] in (S, F)
    if x["tjedan"] and not zamijenjena and x["tjedan"] != "božićno vrijeme" \
            and x["slavlje"] not in ("Uskrs – Nedjelja Uskrsnuća Gospodinova", "Pepelnica",
                                     "Cvjetnica – Nedjelja Muke Gospodnje", "Duhovi – Pedesetnica"):
        dijelovi.append(x["tjedan"])
    if x["slavlje"]:
        oznaka = ", ".join(filter(None, [x["stupanj"], "premješteno" if x["premjesteno"] else ""]))
        dijelovi.append(x["slavlje"] + (f" ({oznaka})" if oznaka else ""))
    if x["svetac"]:
        dijelovi.append(x["svetac"])
    if not dijelovi and x["tjedan"]:
        dijelovi.append(x["tjedan"])
    return " · ".join(dijelovi)
