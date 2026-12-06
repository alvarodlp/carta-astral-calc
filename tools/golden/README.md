# Suite dorada (CALC-04)

Compara el servicio con Swiss Ephemeris. Hay dos entornos porque `pyswisseph` no tiene ruedas
para Python 3.12 y no se quiere compilador: el oráculo se genera una vez en un venv 3.11 y se
guarda como JSON versionado. `pyswisseph` NO está en `pyproject.toml` ni en la imagen.

## Regenerar

```bash
# 1. Ficheros .se1 del oráculo (verificados por SHA-256 en data/oracle.sha256)
uv run python tools/fetch_data.py --set oracle

# 2. Casos (venv principal, Python 3.12; semilla 42 + casos límite)
uv run python -m tools.golden.make_inputs

# 3. Oráculo (venv 3.11 aislado)
uv venv --python 3.11 .venv-oracle
uv pip install --python .venv-oracle/bin/python -r tools/golden/requirements-oracle.txt
.venv-oracle/bin/python tools/golden/make_oracle.py

# 4. Tests
uv run pytest tests/golden -m golden -q
```

`make_oracle.py` aborta si algún `.se1` no coincide con su hash. Los `.se1` no se versionan.

## Política de ΔT

La tolerancia de D-12 (Luna <= 1") solo es alcanzable alineando ΔT: libephemeris y Swiss
difieren ~25 s en 2150. El oráculo `aligned` aplica `swe.set_delta_t_userdef(ΔT de libephemeris)`
(en días) por caso. La variante `native` usa el ΔT automático de Swiss y alimenta un test
informativo (Luna <= 20", Sol <= 3") que detecta cambios de política de ΔT.

## Tolerancias (D-12)

Planetas y Luna <= 1"; cúspides, ASC, MC, Parte de la Fortuna, Quirón, nodo verdadero y Lilith
media <= 1'. No relajar sin decisión explícita.

El oráculo solo se usa en desarrollo y CI, nunca en runtime.
