# carta-astral-calc

Servicio de cálculo **sin estado** para Carta Astral IA: recibe un instante UTC y unas coordenadas
y devuelve la carta natal (`chart.v1`) y la rueda SVG. No persiste nada ni registra datos de nacimiento.

Licencia: **AGPL-3.0-or-later** (ver `LICENSE`).

## Código fuente (AGPL §13)

Cualquier despliegue de este servicio ofrece su código fuente a quien interactúa con él por red. La URL
se configura con la variable de entorno `CALC_SOURCE_URL` y se expone en `GET /v1/version`, campo
`source_url`.

## Atribuciones

- [Kerykeion](https://github.com/g-battaglia/kerykeion) 6.1.1 y libephemeris 4.1.0 (efemérides JPL DE440s), ambos AGPL.
- Swiss Ephemeris se usa únicamente como oráculo de tests de desarrollo (no forma parte del servicio).

## Desarrollo

```
uv sync
uv run python tools/fetch_data.py      # descarga y verifica por SHA-256 los datos LEB2 en data/eph/
uv run pytest tests/unit -q
```

Los binarios LEB2 no se versionan; solo sus hashes (`data/eph.sha256`). `--mirror DIR` permite
reprovisionar desde una copia local.

## Quirón: LEB2 en lugar de SPK

Se registra una desviación respecto a registrar un kernel SPK de Quirón: `register_spk_body` se ignora en
el modo `leb` por defecto y el modo `auto` llama a JPL Horizons en cada carta (lento y filtra el instante).
En su lugar se usa `base_asteroids.leb2` (release `data-v4` de libephemeris), verificado por hash: Quirón
sale con `source="LEB"` y coincide con Swiss Ephemeris a <= 0,75". Un autotest de arranque lo comprueba.

## API

Todos los cuerpos son JSON. `/health` y `/v1/version` no requieren clave; `/v1/natal` exige la cabecera `X-Calc-Key`.

| Método | Ruta | Descripción |
|--------|------|-------------|
| `POST` | `/v1/natal` | `{"utc": "...Z", "lat": .., "lon": .., "time_precision": "exact\|approx\|unknown"}` (`time_precision` opcional, por defecto `exact`) -> cuerpo `chart.v1`; con `unknown` sin ángulos, casas ni Parte de la Fortuna |
| `GET` | `/v1/version` | Versiones del motor, perfil de cálculo, hashes de datos y `source_url` |
| `GET` | `/health` | `{"status": "ok"}` |

Rango de fechas admitido: 1850-01-01 a 2149-12-31 (UTC). Errores: `{"error": {"code": "...", "message": "..."}}`;
los 422 incluyen `details` con `loc` y `msg`, nunca los valores enviados.

```
curl -s -X POST http://calc:8000/v1/natal \
  -H 'X-Calc-Key: <clave-de-ejemplo>' -H 'Content-Type: application/json' \
  -d '{"utc": "1975-03-12T05:30:00Z", "lat": 40.4168, "lon": -3.7038}'
```

Contrato: `docs/openapi.json` (regenerar con `uv run python tools/export_openapi.py`; `--check` para verificar),
ejemplo en `docs/examples/natal_1975-03-12.json` y perfil en `docs/CALC_PROFILE.md`.
Con `CALC_ENV=prod` (por defecto) el arranque exige `CALC_API_KEY` de al menos 32 caracteres y un
`CALC_SOURCE_URL` real (`https://`, sin dominios `.invalid`/`example.*`), y se desactivan `/docs` y `/redoc`.

## Rueda SVG

- `POST /v1/wheel`: solo la rueda natal. `POST /v1/aspect-grid`: solo la rejilla de aspectos. Ambas devuelven `image/svg+xml` con la clave `X-Calc-Key` y el mismo cuerpo que `/v1/natal` (`utc`, `lat`, `lon`, `time_precision`) más `theme` (`classic` por defecto, `dark`, `black-and-white`) y `transparent_background` (false por defecto).
- El idioma es siempre español (`ES`) y no es parámetro. Los aspectos dibujados son exactamente los de `chart.v1` (filtro de orbes aplicado antes de dibujar).
- Los SVG se generan con `remove_css_variables=True` (compatibles con WeasyPrint) y se les eliminan `<title>`, `<desc>` y `aria-labelledby`, que filtraban fecha, hora y lugar. Respuesta con `Cache-Control: no-store`.
- Tests de render (`pytest -m svg`) requieren Pango (WeasyPrint) y poppler (`pdftoppm`): `brew install poppler` / `apt install poppler-utils`. En macOS: `DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib uv run pytest -m svg`.

## Ventana de hora incierta

`POST /v1/window` (clave `X-Calc-Key`): signos posibles, instantes exactos de cambio y casas visitadas de cada cuerpo, y signos/cambios de ASC y MC, en una ventana UTC de hasta 26 h. Contrato `window.v1` (ver `docs/openapi.json` y `docs/examples/window_*.json`).

```bash
curl -s -X POST http://calc:8000/v1/window \
  -H "X-Calc-Key: $CALC_API_KEY" -H "Content-Type: application/json" \
  -d '{"start_utc":"1975-03-12T03:30:00Z","end_utc":"1975-03-12T07:30:00Z","lat":40.4168,"lon":-3.7038}'
```

## Privacidad

El servicio no tiene estado: no escribe en disco, no abre conexiones salientes (política `sealed` de
libephemeris) y no registra cuerpos de petición ni coordenadas ni instantes. Los tests lo verifican.
Debe desplegarse solo en red interna.

## Despliegue (red interna)

```
docker build -t carta-astral-calc:dev .
CALC_API_KEY=$(openssl rand -hex 24) CALC_SOURCE_URL=https://github.com/<usuario>/carta-astral-calc \
  docker compose -f compose.example.yml up -d
```

- La imagen es multi-stage, corre como usuario no root (uid 10001), con datos LEB2 descargados en build y
  verificados por SHA-256 (`data/eph.sha256`; el build falla si no coinciden), sin herramientas de oráculo
  y con la política `sealed` de libephemeris.
- `compose.example.yml` no publica puertos: el servicio solo es accesible desde la red `calc_internal`
  (`internal: true`, sin salida a Internet). Un cliente (la app privada) se une a esa red. Nunca se debe
  enrutar `/v1/*` al exterior.
- Variables de entorno: `CALC_ENV` (`prod` por defecto), `CALC_API_KEY` (obligatoria en prod, al menos
  32 caracteres), `CALC_SOURCE_URL` (URL del código fuente, AGPL §13, expuesta en `/v1/version`; obligatoria en prod),
  `CALC_EPH_DIR`, `CALC_MAX_BODY_BYTES`.
- Contenedor con `read_only`, `cap_drop: ALL`, `no-new-privileges` y límite de memoria de 512 MB.

## CI

`.github/workflows/ci.yml` ejecuta lint, tests unitarios/API/integración, la suite dorada (`-m golden`), la
suite SVG (`-m svg`) y la comprobación del OpenAPI.
