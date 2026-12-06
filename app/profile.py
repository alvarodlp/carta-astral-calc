"""Perfil de cálculo propio y versionado (D-06, D-07, D-08, D-09, D-10).

Cualquier cambio de orbes, aspectos o reglas sube el número de versión.
"""

from __future__ import annotations

PROFILE_VERSION = "calc-profile.2"  # D-18: cualquier cambio de reglas sube la versión

# Orden fijo de los códigos que declara el modo sin hora.
UNKNOWN_LIMITATIONS = ["no_angles", "no_houses", "no_part_of_fortune"]

ASPECT_TYPES = ["conjunction", "opposition", "trine", "square", "sextile", "quincunx"]
MAJOR_ASPECTS = ["conjunction", "opposition", "trine", "square"]

BODY_IDS = {
    "Sun": "sun",
    "Moon": "moon",
    "Mercury": "mercury",
    "Venus": "venus",
    "Mars": "mars",
    "Jupiter": "jupiter",
    "Saturn": "saturn",
    "Uranus": "uranus",
    "Neptune": "neptune",
    "Pluto": "pluto",
    "Chiron": "chiron",
    "True_North_Lunar_Node": "true_node",
    "Mean_Lilith": "mean_lilith",
    "Pars_Fortunae": "part_of_fortune",
    "Ascendant": "asc",
    "Medium_Coeli": "mc",
}
CONTRACT_BODY_ORDER = [
    "sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn", "uranus", "neptune",
    "pluto", "chiron", "true_node", "mean_lilith", "part_of_fortune",
]  # fmt: skip
ANGLE_IDS = ("asc", "mc")

SIGNS = {
    "Ari": "aries", "Tau": "taurus", "Gem": "gemini", "Can": "cancer", "Leo": "leo",
    "Vir": "virgo", "Lib": "libra", "Sco": "scorpio", "Sag": "sagittarius",
    "Cap": "capricorn", "Aqu": "aquarius", "Pis": "pisces",
}  # fmt: skip
SIGN_ORDER = [
    "aries", "taurus", "gemini", "cancer", "leo", "virgo", "libra", "scorpio",
    "sagittarius", "capricorn", "aquarius", "pisces",
]  # fmt: skip

HOUSE_NAMES = [
    "First_House", "Second_House", "Third_House", "Fourth_House", "Fifth_House",
    "Sixth_House", "Seventh_House", "Eighth_House", "Ninth_House", "Tenth_House",
    "Eleventh_House", "Twelfth_House",
]  # fmt: skip
HOUSE_NUMBERS = {name: i + 1 for i, name in enumerate(HOUSE_NAMES)}

# Orbes (grados) por grupo: major = conj/opp/trí/cuad.
ORB_GROUPS = {
    "luminaries": {"members": ["sun", "moon"], "major": 10, "sextile": 8, "quincunx": 3},
    "personal": {"members": ["mercury", "venus", "mars"], "major": 7, "sextile": 7, "quincunx": 3},
    "social_transpersonal": {
        "members": ["jupiter", "saturn", "uranus", "neptune", "pluto"],
        "major": 6,
        "sextile": 6,
        "quincunx": 3,
    },
    "points": {
        "members": ["chiron", "true_node", "mean_lilith"],
        "major": 3,
        "sextile": 3,
        "quincunx": 3,
    },
}
BODY_GROUP = {m: g for g, spec in ORB_GROUPS.items() for m in spec["members"]}

# Orbes máximos que se piden a Kerykeion; el filtrado real lo hace la tabla propia.
KERYKEION_MAX_ORBS = [
    {"name": "conjunction", "orb": 10},
    {"name": "opposition", "orb": 10},
    {"name": "trine", "orb": 10},
    {"name": "square", "orb": 10},
    {"name": "sextile", "orb": 8},
    {"name": "quincunx", "orb": 3},
]

CALC_PROFILE = {
    "version": PROFILE_VERSION,
    "zodiac": "tropical",
    "house_system": "placidus",
    "house_system_fallback": {
        "system": "porphyry",
        "limitation": "house_system_fallback_porphyry",
        "trigger": "kerykeion polar_house_fallbacks (umbral ≈ 66,56°)",
    },
    "lunar_node": "true",
    "lilith": "mean",
    "aspects": list(ASPECT_TYPES),
    "orbs": ORB_GROUPS,
    "orb_rule": "max_of_pair",
    "angle_aspects": ["conjunction"],
    "angle_conjunction_orb": "body_orb",
    "no_aspects": ["part_of_fortune"],
    "part_of_fortune": "sect: day ASC+Moon-Sun, night ASC+Sun-Moon",
    "dignities": (
        "traditional + modern co-rulers as domicile "
        "(uranus/aquarius, neptune/pisces, pluto/scorpio)"
    ),
    "date_range_utc": {
        "min": "1850-01-01T00:00:00Z",
        "max_exclusive": "2150-01-01T00:00:00Z",
    },
    "unknown_time": {
        "omits": ["angles", "houses", "body_house", "part_of_fortune", "angle_aspects"],
        "limitations": UNKNOWN_LIMITATIONS,
    },
    "delta_t_model": "libephemeris default (smh2016)",
}
