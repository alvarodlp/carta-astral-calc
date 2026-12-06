from types import SimpleNamespace

import pytest

from app.aspects import filter_aspects, orb_limit, pair_allows
from app.profile import CALC_PROFILE


@pytest.mark.parametrize(
    ("a", "b", "t", "expected"),
    [
        ("sun", "moon", "square", 10),
        ("sun", "moon", "sextile", 8),
        ("mercury", "venus", "square", 7),
        ("jupiter", "saturn", "trine", 6),
        ("chiron", "true_node", "conjunction", 3),
        ("sun", "venus", "quincunx", 3),
        ("sun", "chiron", "square", 10),
        ("asc", "sun", "conjunction", 10),
        ("mc", "saturn", "conjunction", 6),
    ],
)
def test_orb_limit(a, b, t, expected):
    assert orb_limit(a, b, t) == expected


def test_orb_limit_none_cases():
    assert orb_limit("asc", "sun", "trine") is None
    assert orb_limit("asc", "mc", "conjunction") is None
    assert orb_limit("sun", "moon", "semi-sextile") is None


@pytest.mark.parametrize(
    ("a", "b", "t", "orb", "expected"),
    [
        ("sun", "moon", "square", 8.3, True),
        ("mercury", "venus", "square", 7.5, False),
        ("moon", "mars", "quincunx", 3.2, False),
        ("asc", "sun", "conjunction", 9.0, True),
        ("asc", "sun", "trine", 1.0, False),
        ("mc", "saturn", "conjunction", 6.5, False),
        ("asc", "mc", "conjunction", 0.5, False),
        ("part_of_fortune", "sun", "conjunction", 0.1, False),
        ("moon", "part_of_fortune", "trine", 0.1, False),
        ("sun", "moon", "semi-sextile", 1.0, False),
    ],
)
def test_pair_allows(a, b, t, orb, expected):
    assert pair_allows(a, b, t, orb) is expected


def test_filter_aspects_maps_and_filters():
    def asp(p1, p2, t, orb):
        return SimpleNamespace(p1_name=p1, p2_name=p2, aspect=t, orbit=orb)

    items = [
        asp("Sun", "Moon", "square", 8.3),
        asp("Mercury", "Venus", "square", 7.5),
        asp("Sun", "Descendant", "opposition", 1.0),
        asp("Pars_Fortunae", "Sun", "conjunction", 0.2),
    ]
    kept = filter_aspects(items)
    assert kept == [items[0]]


def test_profile_serialisable_and_no_minor_aspects():
    import json

    json.dumps(CALC_PROFILE)
    assert CALC_PROFILE["version"] == "calc-profile.1"
    assert len(CALC_PROFILE["aspects"]) == 6
