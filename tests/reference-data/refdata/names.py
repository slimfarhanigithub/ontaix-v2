"""Synthetic names: suppliers, people, materials. Built from syllables, so no real company is meant."""

from __future__ import annotations

import random

_SYLLABLES = [
    "ar",
    "bel",
    "cor",
    "dan",
    "el",
    "fen",
    "gar",
    "hal",
    "ist",
    "jor",
    "kel",
    "lum",
    "mar",
    "nor",
    "ost",
    "pra",
    "quin",
    "ros",
    "sel",
    "tor",
    "ul",
    "ver",
    "wen",
    "xan",
    "yor",
    "zel",
    "bri",
    "cal",
    "dor",
    "fir",
    "gol",
    "hen",
    "kar",
    "lin",
    "mon",
    "nel",
    "pol",
    "ran",
    "sta",
    "tel",
    "vik",
    "wal",
]
_WORDS = [
    "Metall",
    "Plast",
    "Tech",
    "Werk",
    "Form",
    "Line",
    "Steel",
    "Pack",
    "Tool",
    "Cast",
    "Flow",
    "Precision",
    "Components",
    "Industrie",
    "Systems",
    "Parts",
    "Elektro",
    "Hydraulik",
    "Fasteners",
]
LEGAL_FORMS = {
    "DE": ["GmbH", "GmbH & Co. KG", "AG"],
    "CZ": ["s.r.o.", "a.s."],
    "FR": ["SARL", "SAS"],
    "PL": ["Sp. z o.o.", "S.A."],
    "NL": ["B.V."],
    "PT": ["Lda.", "S.A."],
    "AT": ["GmbH"],
    "IT": ["S.r.l.", "S.p.A."],
}
SUPPLIER_COUNTRIES = ["DE", "DE", "DE", "CZ", "CZ", "FR", "FR", "PL", "PL", "NL", "PT", "AT", "IT"]

_FIRST = [
    "Anna",
    "Jan",
    "Petra",
    "Lukas",
    "Marie",
    "Tomas",
    "Claire",
    "Julien",
    "Katarzyna",
    "Piotr",
    "Sanne",
    "Daan",
    "Ines",
    "Rui",
    "Eva",
    "Martin",
    "Sophie",
    "Pavel",
    "Lea",
    "Jonas",
    "Hana",
    "Marek",
    "Ana",
]
_LAST = [
    "Novak",
    "Keller",
    "Dubois",
    "Kowalski",
    "de Vries",
    "Santos",
    "Svoboda",
    "Becker",
    "Moreau",
    "Nowak",
    "Jansen",
    "Ferreira",
    "Dvorak",
    "Hofmann",
    "Lefevre",
    "Wojcik",
    "Bakker",
    "Costa",
]

MATERIAL_GROUPS = [
    ("RM01", "Steel sheet"),
    ("RM02", "Aluminium profile"),
    ("RM03", "Plastic granulate"),
    ("CP01", "Fasteners"),
    ("CP02", "Bearings"),
    ("CP03", "Seals"),
    ("CP04", "Electronic parts"),
    ("CP05", "Hydraulic parts"),
    ("PK01", "Packaging"),
    ("MR01", "Maintenance parts"),
]
_MAT_NOUNS = {
    "RM01": ["Sheet", "Coil", "Plate"],
    "RM02": ["Profile", "Bar", "Tube"],
    "RM03": ["Granulate", "Compound"],
    "CP01": ["Bolt", "Nut", "Screw", "Washer"],
    "CP02": ["Bearing", "Bushing"],
    "CP03": ["Seal", "O-ring"],
    "CP04": ["Sensor", "Relay", "Connector"],
    "CP05": ["Valve", "Hose", "Cylinder"],
    "PK01": ["Carton", "Pallet", "Foil"],
    "MR01": ["Belt", "Filter", "Gasket"],
}


def company_stem(rng: random.Random) -> str:
    stem = "".join(rng.choice(_SYLLABLES) for _ in range(rng.choice([2, 2, 3]))).capitalize()
    if rng.random() < 0.55:
        stem = f"{stem} {rng.choice(_WORDS)}"
    return stem


def company_name(rng: random.Random, country: str) -> str:
    return f"{company_stem(rng)} {rng.choice(LEGAL_FORMS[country])}"


def name_variant(name: str, variant: int) -> str:
    """A second spelling of the same supplier, as it appears in real master data."""
    if variant == 0:
        return name.upper()
    if variant == 1:
        return name.replace(" GmbH", " G.m.b.H.").replace(" s.r.o.", " spol. s r.o.").replace(" B.V.", " BV") + (
            "" if any(x in name for x in (" GmbH", " s.r.o.", " B.V.")) else " (2)"
        )
    if variant == 2:
        return name.replace(" ", "  ", 1)
    return name + " - old"


def person_name(rng: random.Random) -> str:
    return f"{rng.choice(_FIRST)} {rng.choice(_LAST)}"


def material_description(rng: random.Random, group: str) -> str:
    noun = rng.choice(_MAT_NOUNS[group])
    return f"{noun} {rng.choice(['M', 'DN', 'S', 'X', 'TP'])}{rng.randint(4, 400)} {rng.choice(['A', 'B', 'C', 'Z'])}"
