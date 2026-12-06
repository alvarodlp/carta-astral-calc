"""Fixtures específicas de la suite dorada (no toca tests/conftest.py)."""

import json
from datetime import datetime
from pathlib import Path

import pytest

_DIR = Path(__file__).resolve().parent


def angdiff_arcsec(a: float, b: float) -> float:
    return abs(((a - b + 180) % 360) - 180) * 3600


def _load(name: str) -> dict:
    return json.loads((_DIR / name).read_text())


INPUTS = {c["id"]: c for c in _load("inputs.json")["cases"]}
ORACLE = {c["id"]: c for c in _load("oracle.json")["cases"]}
CASE_IDS = sorted(INPUTS)

_CACHE: dict[str, dict] = {}


def chart_body(case_id: str) -> dict:
    if case_id not in _CACHE:
        from app.chart import compute_chart

        c = INPUTS[case_id]
        utc = datetime.fromisoformat(c["utc"])
        _CACHE[case_id] = compute_chart(utc, c["lat"], c["lon"]).body
    return _CACHE[case_id]


@pytest.fixture(scope="session")
def golden_inputs() -> dict:
    return INPUTS


@pytest.fixture(scope="session")
def golden_oracle() -> dict:
    return ORACLE


@pytest.fixture(scope="session")
def golden_chart():
    return chart_body
