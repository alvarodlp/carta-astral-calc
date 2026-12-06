# Perfil de cálculo (`calc-profile.2`)

Reglas de interpretación del servicio. Viven en `app/profile.py`, `app/aspects.py` y
`app/dignities.py` y se devuelven en cada respuesta como `calc_profile`.

## Puntos y sistema

- Zodiaco tropical, casas Placidus. Nodo lunar **verdadero** (`true_node`), Lilith **media** (`mean_lilith`).
- Cuerpos: Sol a Plutón, Quirón, nodo verdadero, Lilith media y Parte de la Fortuna (`part_of_fortune`).
  Ángulos: `asc`, `mc`, `dsc` (ASC + 180°), `ic` (MC + 180°); DSC e IC se calculan en código.
- Parte de la Fortuna con secta: de día ASC + Luna − Sol; de noche ASC + Sol − Luna. No tiene aspectos.
- Por encima del círculo polar (≈ 66,56°) Placidus no existe: se usa **Porphyry** y `limitations`
  incluye `house_system_fallback_porphyry`. Nunca se lanza excepción por la latitud.

## Hora desconocida (`time_precision=unknown`)

`time_precision` admite `exact` (por defecto), `approx` y `unknown`. `approx` calcula igual que
`exact` (solo sirve de trazabilidad). Con `unknown` el servicio **nunca** emite:

- ángulos (`angles: null`), casas (`houses: []`) ni casa por cuerpo (`house: null`);
- Parte de la Fortuna (depende del Ascendente);
- aspectos a `asc`/`mc`.

`limitations` lo declara con los códigos estables, en este orden: `no_angles`, `no_houses`,
`no_part_of_fortune`. Longitud y signo de los cuerpos comunes coinciden con el modo `exact`.

## Ventana (`window.v1`)

`POST /v1/window` barre una ventana UTC de hasta 26 h (`start_utc`, `end_utc`, `lat`, `lon`; sin hora local ni lugar en texto). Muestrea con `build_subject` cada 120 s (`step_seconds`; a 60 s una ventana de 26 h no cabe en 3 s) y refina por bisección cada cambio de signo hasta 1 s. Devuelve, para los 13 cuerpos (sin Parte de la Fortuna), los signos posibles en orden de aparición, los instantes de cambio (`from_sign`/`to_sign`) y las casas visitadas; para ASC y MC, signos y cambios. Si alguna muestra cae en el respaldo polar de casas, añade `house_system_fallback_porphyry` a `limitations`. Los cambios se resuelven al segundo (el instante es el primero ya en `to_sign`).

## Aspectos

Solo conjunción, oposición, trígono, cuadratura, sextil y quincuncio. Ningún aspecto menor.
El orbe permitido de un par es el **mayor de los dos** (regla del máximo del par).

| Grupo | Conj./opos./trígono/cuadratura | Sextil | Quincuncio |
|-------|-------------------------------:|-------:|-----------:|
| Sol, Luna | 10° | 8° | 3° |
| Mercurio, Venus, Marte | 7° | 7° | 3° |
| Júpiter, Saturno, Urano, Neptuno, Plutón | 6° | 6° | 3° |
| Quirón, nodo verdadero, Lilith media | 3° | 3° | 3° |

Consecuencia documentada: Sol o Luna con Quirón, nodo o Lilith admiten hasta el orbe del luminar
(p. ej. Sol–Quirón en cuadratura hasta 10°). Esto sigue la regla literal del máximo del par.

- ASC y MC solo admiten **conjunción**, con el orbe del cuerpo que se les une
  (`angle_conjunction_orb = "body_orb"`). No hay aspectos ángulo–ángulo ni con DSC/IC.
- La lista filtrada se aplica una sola vez al `ChartData` de Kerykeion, de modo que el JSON y la
  rueda comparten exactamente los mismos aspectos.

## Dignidades

Lista por planeta (puede haber varias: Mercurio en Piscis = exilio y caída). Tradición clásica para
los 7 planetas antiguos; Urano (Acuario), Neptuno (Piscis) y Plutón (Escorpio) como domicilio de
co-regente moderno (`modern_coruler`). Sin dignidades para Quirón, nodo, Lilith ni Parte de la Fortuna.

## Rango de fechas y ΔT

Instante UTC entre `1850-01-01T00:00:00Z` (incluido) y `2150-01-01T00:00:00Z` (excluido). El modelo
de ΔT es el de libephemeris por defecto; de 2030 a 2150 es extrapolación.

## Datos y precisión

Efemérides LEB2 `base_core` + `base_asteroids` verificadas por SHA-256. Quirón sale de
`base_asteroids` (LEB2), no de un SPK: desviación de D-11 documentada en el README.

Tolerancias de los tests dorados (D-12), contra Swiss Ephemeris con ΔT alineado en el oráculo:

- Planetas y Luna: ≤ 1″.
- Cúspides, ASC y MC: ≤ 1′.
- Quirón, nodos y Lilith: ≤ 1′.

## Versionado

`calc-profile.N`: cualquier cambio de orbes, aspectos o reglas sube N.
