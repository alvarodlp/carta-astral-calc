"""Comprobaciones estáticas de los ficheros de despliegue y CI (sin Docker)."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_dockerfile_hardening():
    d = _read("Dockerfile")
    for needle in (
        "sha256sum -c",
        "USER 10001",
        "LIBEPHEMERIS_NETWORK_POLICY=sealed",
        "--no-dev",
        "--no-access-log",
    ):
        assert needle in d, needle
    for banned in ("pyswisseph", "KERYKEION_LEB_MODE", "weasyprint"):
        assert banned not in d, banned


def test_compose_internal_network_without_ports():
    c = _read("compose.example.yml")
    assert "internal: true" in c
    assert "read_only: true" in c
    assert not re.search(r"^\s+ports:", c, re.MULTILINE)


def test_dockerignore():
    i = _read(".dockerignore")
    assert "data/oracle" in i
    assert "tests" in i


def test_ci_workflow():
    ci = _read(".github/workflows/ci.yml")
    for needle in (
        "-m golden",
        "-m svg",
        "fetch_data.py",
        "poppler-utils",
        "contents: read",
        "uv sync --frozen",
    ):
        assert needle in ci, needle
