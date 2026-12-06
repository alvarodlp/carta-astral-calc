"""Regenera docs/examples/*.json (ejemplos publicados del contrato chart.v1). Solo escritura."""

import json
import os
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

os.environ["CALC_ENV"] = "test"
os.environ.setdefault("CALC_API_KEY", "clave-ficticia-solo-para-exportar-ejemplos-0000")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import app.engine  # noqa: F401  (sella el entorno antes de importar kerykeion)
from app.chart import compute_chart
from app.window import compute_window

UTC_T = datetime(1975, 3, 12, 5, 30, tzinfo=UTC)
LAT, LON = 40.4168, -3.7038

EXAMPLES: dict[str, Callable[[], dict]] = {
    "natal_1975-03-12": lambda: compute_chart(UTC_T, LAT, LON, "exact").body,
    "natal_unknown_1975-03-12": lambda: compute_chart(UTC_T, LAT, LON, "unknown").body,
    "window_1975-03-12_day": lambda: compute_window(
        datetime(1975, 3, 12, tzinfo=UTC), datetime(1975, 3, 13, tzinfo=UTC), LAT, LON
    ),
    "window_1975-03-12_approx": lambda: compute_window(
        datetime(1975, 3, 12, 3, 30, tzinfo=UTC), datetime(1975, 3, 12, 7, 30, tzinfo=UTC), LAT, LON
    ),
}


def main() -> int:
    out = ROOT / "docs" / "examples"
    out.mkdir(parents=True, exist_ok=True)
    for name, build in EXAMPLES.items():
        (out / f"{name}.json").write_text(
            json.dumps(build(), indent=2, ensure_ascii=False) + "\n"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
