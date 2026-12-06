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

## API y Docker

Se documentan al completar los planes correspondientes de la fase.
