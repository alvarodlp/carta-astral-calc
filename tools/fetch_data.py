"""Descarga y verifica por SHA-256 los datos de efemérides (LEB2) y del oráculo (.se1).

Los binarios no se versionan en git: solo sus hashes (data/eph.sha256, data/oracle.sha256).
Uso: uv run python tools/fetch_data.py [--set base|oracle] [--dest DIR] [--mirror DIR]
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEB_URL = "https://github.com/g-battaglia/libephemeris/releases/download/data-v4/{name}"
SE_URL = "https://raw.githubusercontent.com/aloistr/swisseph/master/ephe/{name}"
SETS = {
    "base": {
        "hashes": ROOT / "data" / "eph.sha256",
        "dest": ROOT / "data" / "eph",
        "url": LEB_URL,
        "files": ["base_core.leb2", "base_asteroids.leb2"],
        "first_use": False,
    },
    "oracle": {
        "hashes": ROOT / "data" / "oracle.sha256",
        "dest": ROOT / "data" / "oracle",
        "url": SE_URL,
        "files": ["sepl_18.se1", "semo_18.se1", "seas_18.se1"],
        "first_use": True,
    },
}


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_hashes(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if path.exists():
        for line in path.read_text().splitlines():
            parts = line.split()
            if len(parts) == 2:
                out[parts[1].lstrip("*")] = parts[0]
    return out


def obtain(name: str, url_tpl: str, tmp: Path, mirror: Path | None) -> None:
    if mirror is not None:
        shutil.copyfile(mirror / name, tmp)
    else:
        with (
            urllib.request.urlopen(url_tpl.format(name=name), timeout=120) as r,
            tmp.open("wb") as f,
        ):
            shutil.copyfileobj(r, f)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--set", choices=list(SETS), default="base")
    ap.add_argument("--dest", type=Path)
    ap.add_argument("--mirror", type=Path, help="copiar desde un directorio local")
    ap.add_argument("--hashes", type=Path, help="fichero de hashes alternativo (tests)")
    ap.add_argument("--files", nargs="*", help="subconjunto de ficheros (tests)")
    args = ap.parse_args(argv)

    cfg = SETS[args.set]
    dest: Path = args.dest or cfg["dest"]
    hashes_path: Path = args.hashes or cfg["hashes"]
    hashes = read_hashes(hashes_path)
    files = args.files or cfg["files"]
    dest.mkdir(parents=True, exist_ok=True)

    for name in files:
        target = dest / name
        expected = hashes.get(name)
        if expected and target.exists() and sha256_of(target) == expected:
            print(f"OK (ya verificado): {name}")
            continue
        if not expected and not cfg["first_use"]:
            print(f"ERROR: no hay hash fijado para {name} en {hashes_path}", file=sys.stderr)
            return 1
        fd, tmp_name = tempfile.mkstemp(dir=dest, prefix=f".{name}.", suffix=".part")
        tmp = Path(tmp_name)
        try:
            import os

            os.close(fd)
            obtain(name, cfg["url"], tmp, args.mirror)
            got = sha256_of(tmp)
            if expected and got != expected:
                print(
                    f"ERROR: el SHA-256 de {name} no coincide (esperado {expected}, obtenido {got}).",
                    file=sys.stderr,
                )
                return 1
            tmp.replace(target)
        except Exception as exc:  # noqa: BLE001 - red o copia fallida
            print(f"ERROR al obtener {name}: {exc}", file=sys.stderr)
            return 1
        finally:
            tmp.unlink(missing_ok=True)
        if not expected:
            with hashes_path.open("a") as f:
                f.write(f"{got}  {name}\n")
            print(f"AVISO: hash de {name} fijado por primer uso ({got}); revisalo y commitealo.")
        else:
            print(f"Descargado y verificado: {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
