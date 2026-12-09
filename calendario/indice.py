"""
Generación de índices:
- dist/ids.json: por cada día (año > mes > día) las contemplaciones que corresponden
  según el Evangelio del día (gospel_index.json) y las fiestas fijas (fiestas_fijas.json).
- data/contemplaciones_ciclo.json y data/contemplaciones_tiempo_liturgico.json:
  IDs de contemplaciones agrupados por ciclo (A/B/C) y por tiempo litúrgico.
"""

import json
from datetime import datetime

from .paths import (
    CONTEMPLACIONES_CICLO_JSON, CONTEMPLACIONES_JSON, CONTEMPLACIONES_TIEMPO_JSON,
    FIESTAS_FIJAS_JSON, GOSPEL_INDEX_JSON, IDS_JSON, LECTURAS_DIR,
)


def cargar_json(path, defecto=None):
    if not path.exists():
        return defecto
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def guardar_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def evangelio_del_dia(obj: dict):
    """Devuelve (lectura, lecturaNormalizada) del Evangelio, o de la última lectura."""
    lecturas = obj.get('lecturas') or []
    for lectura in lecturas:
        if lectura.get('titulo', '').lower().startswith('evangelio'):
            return lectura.get('lecturaNombre'), lectura.get('lecturaNombreNormalizado')
    if lecturas:
        return lecturas[-1].get('lecturaNombre'), lecturas[-1].get('lecturaNombreNormalizado')
    return None, None


def generar_ids() -> dict:
    gospel_index = cargar_json(GOSPEL_INDEX_JSON, {})
    fiestas_fijas = cargar_json(FIESTAS_FIJAS_JSON, {})
    resultado = {}
    sin_contemplaciones = []

    for path in sorted(LECTURAS_DIR.glob('*.json')):
        try:
            fecha = datetime.strptime(path.stem, '%Y-%m-%d')
        except ValueError:
            continue
        obj = cargar_json(path, {})
        lectura, normalizada = evangelio_del_dia(obj)
        contemplaciones = list(gospel_index.get(normalizada, [])) if normalizada else []

        fiesta = fiestas_fijas.get(f"{fecha.month}-{fecha.day}")
        if fiesta:
            contemplaciones += fiesta.get('contemplaciones', [])
        contemplaciones = list(dict.fromkeys(contemplaciones))  # sin duplicados, orden estable

        if not contemplaciones:
            sin_contemplaciones.append(path.stem)
            continue
        item = {'lectura': lectura, 'lecturaNormalizada': normalizada,
                'contemplaciones': contemplaciones}
        if fiesta and fiesta.get('nombre'):
            item['fiesta'] = fiesta['nombre']
        resultado.setdefault(str(fecha.year), {}).setdefault(f"{fecha.month:02d}", {})[f"{fecha.day:02d}"] = item

    guardar_json(IDS_JSON, resultado)
    dias = sum(len(d) for meses in resultado.values() for d in meses.values())
    print(f"Archivo generado: {IDS_JSON} ({dias} días con contemplaciones, "
          f"{len(sin_contemplaciones)} días sin coincidencias)")
    return resultado


def agrupar_contemplaciones():
    """Regenera contemplaciones_ciclo.json y contemplaciones_tiempo_liturgico.json."""
    contemplaciones = cargar_json(CONTEMPLACIONES_JSON, [])
    por_ciclo, por_tiempo = {}, {}
    for c in contemplaciones:
        cid = c.get('id')
        if cid is None:
            continue
        if c.get('ciclo'):
            por_ciclo.setdefault(c['ciclo'], []).append(cid)
        if c.get('tiempo_liturgico'):
            por_tiempo.setdefault(c['tiempo_liturgico'], []).append(cid)
    guardar_json(CONTEMPLACIONES_CICLO_JSON, por_ciclo)
    guardar_json(CONTEMPLACIONES_TIEMPO_JSON, por_tiempo)
    print(f"Archivo generado: {CONTEMPLACIONES_CICLO_JSON}")
    print(f"Archivo generado: {CONTEMPLACIONES_TIEMPO_JSON}")
