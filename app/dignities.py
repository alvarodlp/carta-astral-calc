"""Dignidades esenciales: tabla propia (tradicionales + co-regentes modernos como domicilio)."""

from __future__ import annotations

# planeta -> (domicilio, exaltación, exilio, caída)
TRADITIONAL: dict[str, dict[str, tuple[str, ...]]] = {
    "sun": {"domicile": ("leo",), "exaltation": ("aries",), "detriment": ("aquarius",), "fall": ("libra",)},
    "moon": {"domicile": ("cancer",), "exaltation": ("taurus",), "detriment": ("capricorn",), "fall": ("scorpio",)},
    "mercury": {"domicile": ("gemini", "virgo"), "exaltation": ("virgo",), "detriment": ("sagittarius", "pisces"), "fall": ("pisces",)},
    "venus": {"domicile": ("taurus", "libra"), "exaltation": ("pisces",), "detriment": ("aries", "scorpio"), "fall": ("virgo",)},
    "mars": {"domicile": ("aries", "scorpio"), "exaltation": ("capricorn",), "detriment": ("libra", "taurus"), "fall": ("cancer",)},
    "jupiter": {"domicile": ("sagittarius", "pisces"), "exaltation": ("cancer",), "detriment": ("gemini", "virgo"), "fall": ("capricorn",)},
    "saturn": {"domicile": ("capricorn", "aquarius"), "exaltation": ("libra",), "detriment": ("cancer", "leo"), "fall": ("aries",)},
}  # fmt: skip
MODERN_CORULERS = {"uranus": "aquarius", "neptune": "pisces", "pluto": "scorpio"}
_ORDER = ("domicile", "exaltation", "detriment", "fall")


def dignities_for(body_id: str, sign: str) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    table = TRADITIONAL.get(body_id)
    if table is not None:
        for kind in _ORDER:
            if sign in table[kind]:
                out.append({"type": kind, "tradition": "traditional"})
    elif MODERN_CORULERS.get(body_id) == sign:
        out.append({"type": "domicile", "tradition": "modern_coruler"})
    return out
