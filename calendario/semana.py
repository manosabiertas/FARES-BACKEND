"""Contemplaciones de una semana (domingo a sábado), para servir por la API.

Lee dist/ids.json (fecha -> IDs) y data/contemplaciones.json (ID -> datos). Los
archivos se vuelven a leer solo si cambian, así un `python -m calendario indice`
se refleja sin reiniciar la API.
"""

import json
from datetime import date, timedelta
from pathlib import Path

from .liturgia import ciclo_liturgico, tiempo_liturgico
from .paths import CONTEMPLACIONES_JSON, IDS_JSON

_cache: dict[Path, tuple[float, object]] = {}


def _cargar(path: Path, transformar=lambda datos: datos):
    """Lee el JSON (y lo transforma) solo si cambió desde la última vez."""
    mtime = path.stat().st_mtime
    cacheado = _cache.get(path)
    if cacheado is None or cacheado[0] != mtime:
        with open(path, encoding="utf-8") as f:
            _cache[path] = (mtime, transformar(json.load(f)))
    return _cache[path][1]


def _ids() -> dict:
    return _cargar(IDS_JSON)


def _contemplaciones_por_id() -> dict[int, dict]:
    return _cargar(CONTEMPLACIONES_JSON, lambda datos: {c["id"]: c for c in datos})


def domingo_de_la_semana(fecha: date) -> date:
    """Domingo que abre la semana (domingo a sábado) que contiene la fecha."""
    return fecha - timedelta(days=(fecha.weekday() + 1) % 7)


def rango_disponible() -> tuple[str | None, str | None]:
    fechas = [f"{a}-{m}-{d}" for a, meses in _ids().items() for m, dias in meses.items() for d in dias]
    return (min(fechas), max(fechas)) if fechas else (None, None)


def contemplaciones_semana(fecha: date) -> dict:
    domingo = domingo_de_la_semana(fecha)
    ids = _ids()
    por_id = _contemplaciones_por_id()

    dias = []
    contemplaciones = []
    vistos: set[int] = set()
    for i in range(7):
        dia = domingo + timedelta(days=i)
        entrada = ids.get(f"{dia.year}", {}).get(f"{dia.month:02d}", {}).get(f"{dia.day:02d}")
        if not entrada:
            continue
        dias.append({
            "fecha": dia.isoformat(),
            "lectura": entrada.get("lectura"),
            "fiesta": entrada.get("fiesta"),
            "contemplaciones": entrada.get("contemplaciones", []),
        })
        for cid in entrada.get("contemplaciones", []):
            if cid in vistos:
                continue
            vistos.add(cid)
            datos = por_id.get(cid, {"id": cid})
            # "fecha" es el día del calendario; la fecha original de la contemplación va aparte.
            contemplaciones.append({**datos, "fecha_original": datos.get("fecha"), "fecha": dia.isoformat()})

    return {
        "desde": domingo.isoformat(),
        "hasta": (domingo + timedelta(days=6)).isoformat(),
        "tiempo_liturgico": tiempo_liturgico(domingo),
        "ciclo": ciclo_liturgico(domingo),
        "dias": dias,
        "contemplaciones": contemplaciones,
    }
