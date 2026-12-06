"""Reglas de aspectos propias (D-07, D-08): una sola lista alimenta el JSON y la rueda."""

from __future__ import annotations

from typing import Any

from app.profile import ANGLE_IDS, ASPECT_TYPES, BODY_GROUP, BODY_IDS, MAJOR_ASPECTS, ORB_GROUPS


def _body_orb(body_id: str, aspect_type: str) -> float | None:
    group = BODY_GROUP.get(body_id)
    if group is None:
        return None
    spec = ORB_GROUPS[group]
    if aspect_type in MAJOR_ASPECTS:
        return float(spec["major"])
    return float(spec[aspect_type])


def orb_limit(a_id: str, b_id: str, aspect_type: str) -> float | None:
    """Orbe máximo del par (el mayor de ambos); None si el par/aspecto no existe."""
    if aspect_type not in ASPECT_TYPES:
        return None
    if a_id == "part_of_fortune" or b_id == "part_of_fortune":
        return None
    a_angle, b_angle = a_id in ANGLE_IDS, b_id in ANGLE_IDS
    if a_angle and b_angle:
        return None
    if a_angle or b_angle:
        if aspect_type != "conjunction":
            return None
        other = b_id if a_angle else a_id
        return _body_orb(other, aspect_type)
    orbs = [_body_orb(a_id, aspect_type), _body_orb(b_id, aspect_type)]
    if any(o is None for o in orbs):
        return None
    return max(o for o in orbs if o is not None)


def pair_allows(a_id: str, b_id: str, aspect_type: str, orb: float) -> bool:
    limit = orb_limit(a_id, b_id, aspect_type)
    return limit is not None and orb <= limit


def filter_aspects(kerykeion_aspects: list[Any]) -> list[Any]:
    """Conserva solo los aspectos permitidos por el perfil (nombres desconocidos se descartan)."""
    keep = []
    for asp in kerykeion_aspects:
        a = BODY_IDS.get(asp.p1_name)
        b = BODY_IDS.get(asp.p2_name)
        if a is None or b is None:
            continue
        if pair_allows(a, b, asp.aspect, abs(asp.orbit)):
            keep.append(asp)
    return keep
