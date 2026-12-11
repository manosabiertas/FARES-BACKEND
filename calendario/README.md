# Calendario litúrgico

Herramientas de línea de comandos para mantener el calendario litúrgico de las
contemplaciones: descargan (scraping) las lecturas de cada día desde la fuente de
verdad y generan `dist/ids.json`, que indica qué contemplaciones corresponden a
cada fecha.

## Fuente de verdad

`https://www.aciprensa.com/calendario/AAAA-MM-DD`. Desde 2026 esa URL redirige a
EWTN News (`https://www.ewtnnews.com/es/our-faith/daily-readings?date=AAAA-MM-DD`),
y el scraper consulta EWTN directamente. Si la URL cambia otra vez, se puede
indicar la nueva sin tocar el código con la variable `CALENDARIO_FUENTE_URL`
(debe incluir `{fecha}`).

- La fuente publica las lecturas hasta el **fin del año litúrgico en curso**
  (sábado anterior al 1er domingo de Adviento). Las fechas posteriores responden
  200 pero sin lecturas: el scraper las toma como "no publicadas".
- La página actual **no informa el color litúrgico**: los días descargados desde
  esta fuente tienen `"color": null`. `ids.json` no usa el color.

## Flujo de datos

```
fuente (EWTN)
   │  scraping (python -m calendario descargar / actualizar)
   ▼
data/contemplaciones_por_fecha/AAAA-MM-DD.json   ← lecturas del día
   │  + data/gospel_index.json   (cita del Evangelio → IDs de contemplaciones)
   │  + data/fiestas_fijas.json  ("mes-día" → fiesta y contemplaciones)
   │  (python -m calendario indice)
   ▼
dist/ids.json                                    ← resultado final
```

Formato de `dist/ids.json`:

```json
{
  "2026": {
    "12": {
      "06": {
        "lectura": "Mateo 3:1-12",
        "lecturaNormalizada": "Mt3,1-12",
        "contemplaciones": [12345, 23456],
        "fiesta": "…"            // solo si es fiesta fija
      }
    }
  }
}
```

Solo aparecen los días que tienen al menos una contemplación.

La API lo expone en `GET /calendario/semana?fecha=AAAA-MM-DD` (ver `semana.py`), que
es lo que consume el calendario del frontend: después de actualizar `ids.json`
alcanza con desplegar el backend, sin recompilar el frontend.

## Comandos

Todos se ejecutan desde la raíz del proyecto, **con Docker** (recomendado) o con
Python local.

| Comando | Qué hace |
|---|---|
| `estado` | Muestra el ciclo y el tiempo litúrgico de hoy, hasta qué fecha hay lecturas y qué rango cubre `ids.json`. Avisa si quedan menos de 7 días cargados. |
| `actualizar [--desde F] [--hasta F]` | **Comando habitual.** Descarga desde el día siguiente al último cargado hasta el último día publicado y regenera `ids.json`. |
| `descargar DESDE [HASTA] [--forzar]` | Descarga un rango. Omite los días ya descargados (con `--forzar` los vuelve a bajar). Sin `HASTA` sigue hasta el último día publicado. |
| `indice` | Regenera `dist/ids.json` a partir de las lecturas descargadas. |
| `agrupar` | Regenera `data/contemplaciones_ciclo.json` y `data/contemplaciones_tiempo_liturgico.json` a partir de `data/contemplaciones.json`. |
| `revisar [FECHA]` | Muestra la semana (domingo a sábado) de la fecha: evangelio, cita normalizada, si existe en `gospel_index.json`, contemplaciones asignadas y fiestas fijas. Por defecto, la semana actual. |

### Con Docker

```bash
docker compose build                                   # solo la primera vez o si cambia el código

docker compose run --rm calendario estado
docker compose run --rm calendario actualizar
docker compose run --rm calendario descargar 2027-01-01 2027-01-31
docker compose run --rm calendario indice
docker compose run --rm calendario revisar 2026-12-06
```

O con los atajos del `Makefile`:

```bash
make calendario-estado
make calendario-actualizar
make calendario-descargar DESDE=2027-01-01 HASTA=2027-01-31
make calendario-indice
make calendario-agrupar
make calendario-revisar FECHA=2026-12-06
```

El servicio `calendario` de `docker-compose.yml` monta `calendario/data/` y
`calendario/dist/` como volúmenes, así que lo que se descarga o genera queda en
el proyecto (en el host) y no dentro del contenedor. Corre con el usuario 1000
para que los archivos no queden con dueño root (si tu usuario tiene otro UID:
`UID=$(id -u) GID=$(id -g) docker compose run --rm calendario ...`). Este servicio
tiene el perfil `herramientas`, así que `docker compose up` no lo levanta.

### Sin Docker

```bash
pip install -r requirements.txt
python -m calendario estado
python -m calendario actualizar
```

## Actualización automática

El workflow `.github/workflows/calendario-actualizar.yml` corre `actualizar` el
día 1 de cada mes (06:00, hora Argentina). Si hay días nuevos, commitea las
lecturas y `dist/ids.json` a `main` y Railway redespliega el backend. Se puede
lanzar a mano desde GitHub: Actions → "Actualizar calendario litúrgico" → Run
workflow. El procedimiento manual de abajo sigue sirviendo para revisar
evangelios sin contemplaciones (`revisar`) o completar `gospel_index.json`.

## Procedimiento de actualización

1. `make calendario-estado`: ver hasta qué fecha hay datos.
2. `make calendario-actualizar`: baja los días nuevos y regenera `ids.json`.
3. Revisar el resumen: `sin datos` y `errores` deberían ser 0. Los días pendientes
   quedan en `data/log_404.txt` y se reintentan al volver a ejecutar el comando.
4. `make calendario-revisar FECHA=<algún domingo nuevo>`: controlar que los
   evangelios tengan contemplaciones. Si aparece "No existe en gospel_index.json",
   esa cita no tiene contemplaciones asociadas (se completa en
   `data/gospel_index.json` y se vuelve a correr `make calendario-indice`).
5. Commitear los cambios de `calendario/data/` y `calendario/dist/ids.json`.

**Cuándo hacerlo:** al menos una vez al año, apenas la fuente publique el nuevo
año litúrgico (cerca del 1er domingo de Adviento, fines de noviembre). `estado`
avisa cuando quedan menos de 7 días cargados.

Si se modifica `data/contemplaciones.json`, correr `agrupar` y después `indice`.

## Estructura

```
calendario/
├── __main__.py     # CLI (python -m calendario …)
├── scraper.py      # descarga y parseo de la fuente
├── indice.py       # genera ids.json y las agrupaciones por ciclo/tiempo
├── revisar.py      # revisión semanal
├── liturgia.py     # cálculo de ciclo (A/B/C) y tiempo litúrgico
├── paths.py        # rutas de datos
├── data/
│   ├── contemplaciones_por_fecha/   # un JSON por día (salida del scraper)
│   ├── contemplaciones.json         # catálogo de contemplaciones
│   ├── contemplaciones_ciclo.json   # generado por `agrupar`
│   ├── contemplaciones_tiempo_liturgico.json  # generado por `agrupar`
│   ├── gospel_index.json            # cita normalizada → IDs (mantenido a mano)
│   └── fiestas_fijas.json           # "mes-día" → fiesta (mantenido a mano)
└── dist/
    └── ids.json                     # resultado final
```

## Si el scraper deja de encontrar lecturas

Si `actualizar` termina enseguida con "3 días seguidos sin datos" aunque la
fecha ya debería estar publicada, probablemente la fuente cambió su HTML. El
parseo está en `parsear_lecturas()` de `scraper.py` y hoy depende de:

- cada lectura está en un `<h2>` (título: "Primera Lectura", "Salmo", "Evangelio"…)
  cuyo contenedor tiene un `span.scripture-ref` con la cita ("Marcos 13:33-37");
- cada versículo es un `<p>` del mismo contenedor con un `<sup>` que contiene el
  número.

La cita se normaliza con `normalizar_cita()` ("Marcos 13:33-37" → "Mc13,33-37"),
que es la clave usada en `gospel_index.json`.

Origen: este módulo reemplaza al proyecto `calendario2` (scraper de aciprensa),
cuyos datos se migraron aquí.
