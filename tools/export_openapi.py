"""Exporta (o comprueba con --check) docs/openapi.json, el contrato público del servicio."""

import json
import os
import sys
from pathlib import Path

os.environ["CALC_ENV"] = "test"
os.environ.setdefault("CALC_API_KEY", "clave-ficticia-solo-para-exportar-openapi-0000")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.main import create_app


def canonical(spec: dict) -> str:
    return json.dumps(spec, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def main() -> int:
    target = ROOT / "docs" / "openapi.json"
    text = canonical(create_app().openapi())
    if "--check" in sys.argv:
        if not target.exists() or target.read_text() != text:
            print("docs/openapi.json no coincide con la app; regenera con tools/export_openapi.py")
            return 1
        return 0
    target.write_text(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
