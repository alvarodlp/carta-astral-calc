import pytest

import app.engine  # noqa: F401  (configura libephemeris antes de importar kerykeion)
from app.dignities import TRADITIONAL, dignities_for
from app.profile import SIGN_ORDER


def types(body, sign):
    return [d["type"] for d in dignities_for(body, sign)]


def test_saturn_cases():
    assert types("saturn", "capricorn") == ["domicile"]
    assert types("saturn", "libra") == ["exaltation"]
    assert types("saturn", "cancer") == ["detriment"]
    assert types("saturn", "aries") == ["fall"]


def test_mercury_pisces_detriment_and_fall():
    assert types("mercury", "pisces") == ["detriment", "fall"]


@pytest.mark.parametrize(
    ("b", "s"), [("pluto", "scorpio"), ("uranus", "aquarius"), ("neptune", "pisces")]
)
def test_modern_coruler(b, s):
    assert dignities_for(b, s) == [{"type": "domicile", "tradition": "modern_coruler"}]


def test_empty_cases():
    assert dignities_for("chiron", "virgo") == []
    assert dignities_for("sun", "gemini") == []
    assert dignities_for("pluto", "aries") == []
    assert dignities_for("part_of_fortune", "leo") == []


def test_cross_check_with_kerykeion():
    from kerykeion import AstrologicalSubjectFactory

    kmap = {
        "Domicile": "domicile",
        "Exaltation": "exaltation",
        "Detriment": "detriment",
        "Fall": "fall",
    }
    names = ["sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn"]
    checked = 0
    # Barrido de fechas: cada sujeto sitúa a los planetas en signos distintos
    for year in range(1900, 2100, 4):
        for month in (1, 4, 7, 10):
            s = AstrologicalSubjectFactory.from_iso_utc_time(
                "t", f"{year}-{month:02d}-15T12:00:00Z", city="-", nation="--", tz_str="UTC",
                online=False, lng=0.0, lat=40.0, calculate_dignities=True,
            )  # fmt: skip
            for n in names:
                p = getattr(s, n)
                k = getattr(p, "essential_dignity", None)
                kv = getattr(k, "value", k)
                if kv in kmap:
                    sign = {"Ari": "aries", "Tau": "taurus", "Gem": "gemini", "Can": "cancer", "Leo": "leo",
                            "Vir": "virgo", "Lib": "libra", "Sco": "scorpio", "Sag": "sagittarius",
                            "Cap": "capricorn", "Aqu": "aquarius", "Pis": "pisces"}[p.sign]  # fmt: skip
                    assert kmap[kv] in types(n, sign), (n, sign, kv)
                    checked += 1
    assert checked > 50


def test_table_covers_all_signs_consistently():
    for planet, t in TRADITIONAL.items():
        for kind, signs in t.items():
            assert all(s in SIGN_ORDER for s in signs), (planet, kind)
