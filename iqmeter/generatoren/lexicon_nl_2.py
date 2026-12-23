"""Tweede Nederlandse woordenlijst (vraagbank v1.1). Zelfde opzet als lexicon_nl.

Nadruk op de randen (niveau 1 en 4–5). Geen doelwoorden die al in lijst 1 voorkomen
(gecontroleerd in tests/test_backend.py).
"""

SYNONIEMEN = [
    ("nat", "vochtig", 1), ("klein", "gering", 1), ("vertellen", "verhalen", 1), ("kijken", "zien", 1), ("hulp", "steun", 1),
    ("taak", "opdracht", 1), ("weg", "route", 1), ("dik", "gezet", 1), ("schoon", "proper", 1), ("klaar", "gereed", 1),
    ("fout", "vergissing", 1), ("ruzie", "twist", 1), ("gauw", "spoedig", 1),
    ("leeg", "ledig", 1), ("vies", "smerig", 1), ("raar", "vreemd", 1), ("plek", "plaats", 1), ("dom", "onnozel", 1),
    ("idee", "inval", 2), ("bang maken", "afschrikken", 2), ("schitterend", "prachtig", 2), ("zorgvuldig", "nauwgezet", 2), ("verwachten", "voorzien", 2),
    ("inzicht", "begrip", 2), ("beoordelen", "evalueren", 3), ("verzwakken", "ondermijnen", 3), 
    ("onstuimig", "heftig", 3), ("argwanend", "achterdochtig", 3), ("gelaten", "berustend", 4), ("schrander", "pienter", 3), ("ijdel", "zelfingenomen", 3),
    ("bedaren", "kalmeren", 3), ("ontberen", "missen", 4), ("bedremmeld", "beteuterd", 4), ("halsstarrig", "eigenzinnig", 4), ("nalatig", "achteloos", 4),
    ("verkwikkend", "verfrissend", 4), ("onbezonnen", "ondoordacht", 4), ("verheerlijken", "ophemelen", 4), ("ongerijmd", "absurd", 4), ("weifelen", "aarzelen", 4),
    ("baldadig", "uitgelaten", 5), ("schielijk", "haastig", 5), ("wrevelig", "geërgerd", 4), ("bijtijds", "tijdig", 4),
    ("vermetel", "roekeloos", 5), ("deemoedig", "ootmoedig", 5), ("gezwollen", "hoogdravend", 5), ("dralen", "talmen", 5), ("bars", "nors", 4),
    ("schalks", "ondeugend", 5), ("onverdroten", "onvermoeibaar", 5), ("tergend", "uitdagend", 4), 
    ("kwistig", "gul", 5), ("bestendig", "duurzaam", 4), ("onthutst", "ontsteld", 5), ("gedwee", "onderdanig", 4), ("wrang", "zuur", 4),
    ("nonchalant", "onverschillig", 3), ("idioom", "zegswijze", 4), ("ironisch", "spottend", 3), ("zakelijk", "nuchter", 3), ("hypothese", "veronderstelling", 4),
    ("anoniem", "naamloos", 3), ("discreet", "kies", 5), ("ambivalent", "tweeslachtig", 5), ("cruciaal", "doorslaggevend", 3), ("triviaal", "alledaags", 4),
    ("excessief", "buitensporig", 4), ("perplex", "verbluft", 4), ("onorthodox", "onconventioneel", 5), ("paradox", "schijnbare tegenstrijdigheid", 5), ("sereen", "vredig", 4),
]

ANTONIEMEN = [
    ("hoog", "laag", 1), ("lachen", "huilen", 1), ("binnen", "buiten", 1), ("nieuw", "oud", 1),
    ("aankomen", "vertrekken", 1), ("dag", "nacht", 1), ("vol", "leeg", 1), ("kopen", "verkopen", 1),
    ("vragen", "antwoorden", 1), ("zoet", "zuur", 1), ("sterk", "zwak", 1), ("ruw", "glad", 1), ("dichtbij", "veraf", 1),
    ("onschuldig", "schuldig", 2), ("bevestigen", "ontkennen", 2), ("toegeven", "volhouden", 3), ("geboorte", "dood", 1), ("meerderheid", "minderheid", 2),
    ("onderschatten", "overschatten", 2), ("verheffen", "vernederen", 3), ("bescheidenheid", "hoogmoed", 3), ("schuchter", "vrijpostig", 4),
    ("ijverig", "lui", 2), ("geheim", "openbaar", 2), ("chronisch", "acuut", 4), ("verzachten", "verergeren", 3),
    ("sceptisch", "goedgelovig", 4), ("stilstand", "vooruitgang", 3), ("intrinsiek", "extrinsiek", 5), ("introvert", "extravert", 3), ("ascese", "genotzucht", 5),
    ("analoog", "digitaal", 3), ("onomkeerbaar", "omkeerbaar", 3), ("monoloog", "dialoog", 3),
    ("micro", "macro", 3), ("orthodox", "vrijzinnig", 5), 
    ("synchroon", "asynchroon", 4), ("prozaïsch", "poëtisch", 5), ("kakofonie", "welluidendheid", 5), ("ontvlambaar", "onbrandbaar", 3), ("misantroop", "mensenvriend", 5),
]

CATEGORIEEN = {
    "keukengerei": (["pollepel", "garde", "vergiet", "rasp", "deegroller", "schuimspaan", "pan", "zeef"], 1),
    "sporten": (["voetbal", "tennis", "judo", "roeien", "wielrennen", "hockey", "zwemmen", "boogschieten"], 1),
    "kledingstukken": (["broek", "trui", "jas", "rok", "sjaal", "hemd", "vest", "jurk"], 1),
    "vervoermiddelen": (["fiets", "trein", "tram", "boot", "vliegtuig", "bus", "metro", "helikopter"], 1),
    "specerijen": (["kaneel", "nootmuskaat", "kruidnagel", "komijn", "kardemom", "saffraan", "paprika", "kurkuma"], 2),
    "roofvogels": (["havik", "buizerd", "valk", "arend", "sperwer", "wouw", "kiekendief", "visarend"], 3),
    "botten": (["dijbeen", "sleutelbeen", "scheenbeen", "ellepijp", "spaakbeen", "borstbeen", "kuitbeen", "schouderblad"], 3),
    "muziekstijlen": (["jazz", "blues", "reggae", "opera", "hiphop", "techno", "punk", "flamenco"], 2),
    "staatsvormen": (["monarchie", "republiek", "dictatuur", "theocratie", "oligarchie", "federatie", "democratie", "anarchie"], 4),
    "geologische perioden": (["jura", "krijt", "trias", "perm", "devoon", "siluur", "carboon", "ordovicium"], 5),
    "versvoeten": (["jambe", "trochee", "dactylus", "anapest", "spondee", "amfibrachys"], 5),
    "kerkelijke ambten": (["paus", "kardinaal", "bisschop", "pastoor", "diaken", "abt", "kapelaan", "deken"], 4),
}

RELATIES = {
    "geluid": ("dier → geluid", [("hond", "blaffen"), ("kat", "miauwen"), ("koe", "loeien"), ("paard", "hinniken"), ("ezel", "balken"), ("leeuw", "brullen"), ("uil", "oehoeën"), ("slang", "sissen")], 2),
    "materiaal": ("voorwerp → materiaal", [("vensterruit", "glas"), ("band", "rubber"), ("kaars", "was"), ("standbeeld", "brons"), ("mand", "riet"), ("dakpan", "klei"), ("zeil", "canvas"), ("kurk", "schors")], 3),
    "tegendeel_beroep": ("beroep → wie het ontvangt", [("arts", "patiënt"), ("leraar", "leerling"), ("advocaat", "cliënt"), ("winkelier", "klant"), ("gastheer", "gast"), ("chauffeur", "passagier"), ("trainer", "pupil"), ("verhuurder", "huurder")], 2),
    "werkplaats": ("beroep → werkplaats", [("bakker", "bakkerij"), ("rechter", "rechtbank"), ("piloot", "cockpit"), ("monnik", "klooster"), ("acteur", "toneel"), ("mijnwerker", "mijn"), ("brouwer", "brouwerij"), ("astronoom", "observatorium")], 2),
    "vrouwelijk": ("mannelijk → vrouwelijk", [("hengst", "merrie"), ("stier", "koe"), ("haan", "hen"), ("ram", "ooi"), ("beer", "zeug"), ("woerd", "eend"), ("gent", "gans"), ("bok", "geit")], 4),
    "oorsprong": ("product → grondstof", [("wijn", "druif"), ("papier", "hout"), ("kaas", "melk"), ("suiker", "biet"), ("brood", "graan"), ("linnen", "vlas"), ("zijde", "cocon"), ("chocolade", "cacao")], 3),
}

NIVEAU_B = {1: -2.1, 2: -0.9, 3: 0.0, 4: 0.9, 5: 1.8}
