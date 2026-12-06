import hashlib
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "tools" / "fetch_data.py"


def _run(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args], check=False, capture_output=True, text=True
    )


def test_hash_erroneo_sale_1_y_no_deja_fichero(tmp_path):
    mirror = tmp_path / "mirror"
    mirror.mkdir()
    (mirror / "x.leb2").write_bytes(b"contenido")
    hashes = tmp_path / "h.sha256"
    hashes.write_text("0" * 64 + "  x.leb2\n")
    dest = tmp_path / "dest"
    r = _run(
        "--mirror", str(mirror), "--hashes", str(hashes), "--dest", str(dest), "--files", "x.leb2"
    )
    assert r.returncode == 1
    assert not (dest / "x.leb2").exists()
    assert list(dest.glob("*.part")) == []


def test_hash_correcto_instala_fichero(tmp_path):
    mirror = tmp_path / "mirror"
    mirror.mkdir()
    (mirror / "x.leb2").write_bytes(b"contenido")
    hashes = tmp_path / "h.sha256"
    hashes.write_text(hashlib.sha256(b"contenido").hexdigest() + "  x.leb2\n")
    dest = tmp_path / "dest"
    r = _run(
        "--mirror", str(mirror), "--hashes", str(hashes), "--dest", str(dest), "--files", "x.leb2"
    )
    assert r.returncode == 0
    assert (dest / "x.leb2").read_bytes() == b"contenido"
