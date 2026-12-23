"""Nederlandse woordenlijst voor verbale vragen (AI-opgesteld, door tweede AI gecontroleerd).

Niveau 1 = heel gangbaar … 5 = zeldzaam/formeel. Niveau bepaalt de aangenomen moeilijkheid.
Verbale vragen meten ook taal en opleiding: ze zijn als taalgebonden gelabeld.
"""

# (woord, synoniem, niveau)
SYNONIEMEN = [
    ("snel", "vlug", 1), ("groot", "fors", 1), ("blij", "vrolijk", 1), ("beginnen", "starten", 1), ("praten", "spreken", 1),
    ("mooi", "fraai", 1), ("bang", "angstig", 1), ("stil", "rustig", 1), ("kiezen", "selecteren", 1), ("dapper", "moedig", 1),
    ("eind", "slot", 1), ("antwoord", "reactie", 1), ("ziek", "onwel", 1), ("rijk", "welgesteld", 2), ("slim", "verstandig", 1),
    ("woedend", "razend", 2), ("helpen", "bijstaan", 2), ("vreemd", "eigenaardig", 2), ("zeker", "stellig", 2), ("vermoeid", "afgemat", 2),
    ("beroemd", "vermaard", 2), ("oud", "bejaard", 2), ("eerlijk", "oprecht", 2), ("gevaar", "risico", 2), ("doel", "oogmerk", 3),
    ("vernielen", "verwoesten", 2), ("beloven", "toezeggen", 2), ("geschikt", "passend", 2), ("verbieden", "ontzeggen", 3), ("lui", "traag", 2),
    ("toestaan", "veroorloven", 3), ("gewoonte", "gebruik", 2), ("bedriegen", "misleiden", 2), ("vooruitgang", "progressie", 2), ("verlangen", "hunkeren", 3),
    ("verdriet", "smart", 3), ("arrogant", "verwaand", 2), ("zuinig", "spaarzaam", 2), ("schat", "kleinood", 4), ("eigenwijs", "koppig", 2),
    ("nauwkeurig", "precies", 2), ("onderzoeken", "nagaan", 2), ("verbazing", "verwondering", 2), ("tijdelijk", "voorlopig", 2), ("talrijk", "veelvuldig", 3),
    ("bescheiden", "nederig", 3), ("plechtig", "statig", 3), ("verwaarlozen", "veronachtzamen", 4), ("vergankelijk", "voorbijgaand", 3), ("bedachtzaam", "omzichtig", 3),
    ("onbeduidend", "nietig", 3), ("aanmatigend", "pretentieus", 4), ("beknopt", "bondig", 3), ("verzinnen", "fantaseren", 2), ("hinderen", "belemmeren", 3),
    ("inschikkelijk", "meegaand", 4), ("misnoegd", "ontstemd", 4), ("gestaag", "geleidelijk", 3), ("schroom", "verlegenheid", 4), ("gul", "royaal", 2),
    ("listig", "sluw", 3), ("kribbig", "prikkelbaar", 3), ("weelderig", "overdadig", 3), ("verguizen", "beschimpen", 5), ("omineus", "onheilspellend", 5),
    ("laconiek", "onaangedaan", 5), ("apathisch", "lusteloos", 4), ("eloquent", "welsprekend", 4), ("frivool", "lichtzinnig", 4), ("integer", "onkreukbaar", 4),
    ("obstinaat", "weerspannig", 5), ("pertinent", "beslist", 5), ("sardonisch", "spottend", 5), ("futiel", "onbelangrijk", 4), ("diffuus", "vaag", 4),
    ("prudent", "voorzichtig", 5), ("ambigu", "dubbelzinnig", 4), ("cynisch", "sarcastisch", 4), ("efemeer", "kortstondig", 5), ("pedant", "schoolmeesterachtig", 5),
    ("mediocre", "middelmatig", 5), ("loyaal", "trouw", 3), ("tenacieus", "volhardend", 5), ("evident", "duidelijk", 3), ("expliciet", "uitdrukkelijk", 3),
    ("autonoom", "zelfstandig", 3), ("vitaal", "levenskrachtig", 3), ("arbitrair", "willekeurig", 4), ("abrupt", "plotseling", 3), ("subtiel", "fijnzinnig", 4),
    ("solide", "stevig", 2), ("ridicuul", "belachelijk", 4), ("adequaat", "toereikend", 4), ("lucide", "helder", 5), ("prominent", "vooraanstaand", 3),
    ("rigoureus", "streng", 4), ("manco", "gebrek", 4), ("pompeus", "hoogdravend", 4), ("profaan", "werelds", 5),
]

# (woord, tegenovergestelde, niveau)
ANTONIEMEN = [
    ("warm", "koud", 1), ("open", "dicht", 1), ("winnen", "verliezen", 1), ("begin", "einde", 1), ("zwaar", "licht", 1),
    ("vroeg", "laat", 1), ("vriend", "vijand", 1), ("geven", "nemen", 1), ("diep", "ondiep", 1), ("droog", "nat", 1),
    ("schaars", "overvloedig", 3), ("vergroten", "verkleinen", 1), ("toenemen", "afnemen", 1), ("aanvallen", "verdedigen", 2), ("kalm", "opgewonden", 2),
    ("gierig", "vrijgevig", 2), ("vertrouwen", "wantrouwen", 2), ("tijdelijk", "blijvend", 2), ("eenvoudig", "ingewikkeld", 2), ("toestaan", "verbieden", 2),
    ("beginner", "expert", 2), ("verleden", "toekomst", 1), ("bescheiden", "opschepperig", 2), ("optimist", "pessimist", 2), ("bewijzen", "weerleggen", 3),
    ("verwerpen", "aanvaarden", 3), ("vluchtig", "grondig", 3), ("export", "import", 2), ("objectief", "subjectief", 3), ("abstract", "concreet", 3),
    ("formeel", "informeel", 2), ("actief", "passief", 2), ("vertragen", "versnellen", 2), ("instemmen", "weigeren", 2), ("zinnig", "zinloos", 3),
    ("expliciet", "impliciet", 4), ("lof", "kritiek", 2), ("orde", "chaos", 2), ("kwalitatief", "kwantitatief", 4), ("theorie", "praktijk", 2),
    ("loyaal", "trouweloos", 3), ("bloei", "verval", 3), ("vergeten", "onthouden", 1), ("helder", "troebel", 2), ("onderdanig", "dominant", 3),
    ("absoluut", "relatief", 4), ("zegen", "vloek", 3), ("rijkdom", "armoede", 2), ("sober", "uitbundig", 3), ("verplicht", "vrijwillig", 2),
    ("altruïstisch", "egoïstisch", 4), ("homogeen", "heterogeen", 4), ("optimaal", "suboptimaal", 4), ("progressief", "conservatief", 3), ("inductief", "deductief", 5),
    ("convex", "concaaf", 5), ("explosie", "implosie", 4), ("prospectief", "retrospectief", 5), ("euforie", "neerslachtigheid", 4), ("synthese", "analyse", 4),
    ("centraal", "perifeer", 4), ("latent", "manifest", 5), ("frugaal", "verkwistend", 5), ("adagio", "allegro", 5),
    ("ontwaken", "inslapen", 2), ("zenit", "nadir", 5), ("bijval", "afkeuring", 3), ("standvastig", "wispelturig", 3), ("vermeerderen", "verminderen", 2),
]

# categorie: (leden, niveau). "Hoort er niet bij"-vragen: 4 leden + 1 indringer uit een andere categorie.
CATEGORIEEN = {
    "fruit": (["appel", "peer", "banaan", "kiwi", "pruim", "mango", "kers", "ananas"], 1),
    "groenten": (["prei", "wortel", "spinazie", "broccoli", "selder", "courgette", "aubergine", "witloof"], 1),
    "bomen": (["eik", "beuk", "berk", "wilg", "den", "linde", "esdoorn", "populier"], 1),
    "zoogdieren": (["paard", "walvis", "vleermuis", "dolfijn", "olifant", "egel", "konijn", "vos"], 2),
    "vogels": (["mus", "merel", "pinguïn", "uil", "reiger", "struisvogel", "zwaluw", "ekster"], 1),
    "insecten": (["mier", "bij", "kever", "vlinder", "mug", "sprinkhaan", "libel", "wesp"], 2),
    "muziekinstrumenten": (["viool", "trompet", "harp", "piano", "fluit", "trom", "cello", "hobo"], 1),
    "meubels": (["stoel", "kast", "tafel", "bed", "bank", "dressoir", "kruk", "bureau"], 1),
    "kleuren": (["rood", "blauw", "groen", "geel", "paars", "oranje", "bruin", "turkoois"], 1),
    "metalen": (["ijzer", "koper", "zilver", "lood", "tin", "zink", "aluminium", "nikkel"], 2),
    "edelstenen": (["robijn", "smaragd", "saffier", "diamant", "topaas", "opaal", "amethist", "jade"], 3),
    "planeten": (["Mars", "Venus", "Jupiter", "Saturnus", "Mercurius", "Neptunus", "Uranus", "Aarde"], 2),
    "lichaamsdelen inwendig": (["lever", "nier", "long", "milt", "maag", "darm", "alvleesklier", "hart"], 2),
    "weerverschijnselen": (["regen", "hagel", "sneeuw", "mist", "onweer", "storm", "ijzel", "motregen"], 1),
    "schrijfgerei": (["pen", "potlood", "krijt", "stift", "vulpen", "balpen", "markeerstift", "houtskool"], 1),
    "eenheden van lengte": (["meter", "duim", "mijl", "voet", "el", "kilometer", "lichtjaar", "millimeter"], 3),
    "literaire genres": (["roman", "novelle", "sonnet", "essay", "toneel", "epos", "kortverhaal", "fabel"], 4),
    "wiskundige vormen": (["driehoek", "cirkel", "trapezium", "ruit", "parallellogram", "zeshoek", "ellips", "vierkant"], 2),
    "emoties": (["woede", "vreugde", "angst", "verdriet", "afkeer", "verbazing", "schaamte", "jaloezie"], 2),
    "bouwkundige elementen": (["gevel", "fundering", "dakgoot", "balk", "kozijn", "latei", "pilaar", "spant"], 4),
    "stijlfiguren": (["metafoor", "hyperbool", "ironie", "alliteratie", "eufemisme", "litotes", "personificatie", "oxymoron"], 5),
    "filosofische stromingen": (["stoïcisme", "existentialisme", "empirisme", "rationalisme", "nihilisme", "utilitarisme", "scepticisme", "idealisme"], 5),
}

# relatie: (beschrijving, [(A, B), ...], niveau)
RELATIES = {
    "jong": ("dier → jong", [("koe", "kalf"), ("paard", "veulen"), ("schaap", "lam"), ("hond", "pup"), ("varken", "big"), ("kikker", "kikkervisje"), ("kip", "kuiken"), ("geit", "bokje")], 1),
    "woonplaats": ("dier → verblijf", [("vogel", "nest"), ("bij", "korf"), ("paard", "stal"), ("hond", "hok"), ("konijn", "hol"), ("bever", "burcht"), ("spin", "web"), ("varken", "kot")], 1),
    "werktuig": ("beroep → werktuig", [("schilder", "penseel"), ("timmerman", "hamer"), ("kapper", "schaar"), ("chirurg", "scalpel"), ("visser", "net"), ("smid", "aambeeld"), ("tuinman", "hark"), ("dirigent", "baton")], 2),
    "deel": ("deel → geheel", [("blad", "boom"), ("pagina", "boek"), ("spaak", "wiel"), ("toets", "piano"), ("vinger", "hand"), ("trede", "trap"), ("schakel", "ketting"), ("kamer", "huis")], 2),
    "groep": ("individu → groep", [("wolf", "roedel"), ("vis", "school"), ("koe", "kudde"), ("bij", "zwerm"), ("soldaat", "leger"), ("ster", "sterrenbeeld"), ("muzikant", "orkest"), ("speler", "ploeg")], 2),
    "meting": ("grootheid → meetinstrument", [("temperatuur", "thermometer"), ("tijd", "klok"), ("gewicht", "weegschaal"), ("luchtdruk", "barometer"), ("snelheid", "snelheidsmeter"), ("hoek", "gradenboog"), ("stroom", "ampèremeter"), ("afstand", "meetlint")], 3),
    "versterking": ("lichte → sterke vorm", [("warm", "heet"), ("koel", "ijskoud"), ("blij", "extatisch"), ("moe", "uitgeput"), ("boos", "woedend"), ("nat", "doorweekt"), ("bang", "doodsbang"), ("hongerig", "uitgehongerd")], 3),
    "wetenschap": ("onderwerp → wetenschap", [("sterren", "astronomie"), ("planten", "botanie"), ("insecten", "entomologie"), ("gesteenten", "geologie"), ("vogels", "ornithologie"), ("geld", "economie"), ("ziekten", "pathologie"), ("bloed", "hematologie")], 4),
    "verzamelaar": ("object → verzamelaar", [("postzegels", "filatelist"), ("munten", "numismaat"), ("boeken", "bibliofiel"), ("vlinders", "lepidopterist"), ("wijn", "oenofiel")], 5),
    "vrees": ("object → fobie", [("hoogte", "acrofobie"), ("spinnen", "arachnofobie"), ("water", "hydrofobie"), ("vreemden", "xenofobie"), ("kleine ruimtes", "claustrofobie")], 5),
}

NIVEAU_B = {1: -1.8, 2: -0.9, 3: 0.0, 4: 0.9, 5: 1.7}
