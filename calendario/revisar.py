"""Muestra, para la semana (domingo a sábado) de una fecha, evangelio, índice y fiestas."""

from datetime import date, timedelta

from .indice import cargar_json, evangelio_del_dia
from .liturgia import ciclo_liturgico, tiempo_liturgico
from .paths import FIESTAS_FIJAS_JSON, GOSPEL_INDEX_JSON, IDS_JSON, LECTURAS_DIR


def revisar_semana(fecha: date):
    ids = cargar_json(IDS_JSON, {})
    gospel_index = cargar_json(GOSPEL_INDEX_JSON, {})
    fiestas_fijas = cargar_json(FIESTAS_FIJAS_JSON, {})

    domingo = fecha - timedelta(days=(fecha.weekday() + 1) % 7)
    sabado = domingo + timedelta(days=6)
    print(f"Revisando desde {domingo} hasta {sabado}:\n")

    actual = domingo
    while actual <= sabado:
        print(f"Fecha: {actual}  (ciclo {ciclo_liturgico(actual)}, {tiempo_liturgico(actual)})")
        path = LECTURAS_DIR / f"{actual.isoformat()}.json"
        if path.exists():
            lectura, normalizada = evangelio_del_dia(cargar_json(path, {}))
            print(f"  Evangelio: {lectura}")
            print(f"  lecturaNormalizada: {normalizada}")
            if normalizada and normalizada not in gospel_index:
                print("  No existe en gospel_index.json")
        else:
            print("  No hay lecturas descargadas para esta fecha.")

        idx = ids.get(str(actual.year), {}).get(f"{actual.month:02d}", {}).get(f"{actual.day:02d}")
        if idx and idx.get('contemplaciones'):
            print(f"  Contemplaciones: {', '.join(str(c) for c in idx['contemplaciones'])}")
        else:
            print("  Sin contemplaciones en ids.json.")

        fiesta = fiestas_fijas.get(f"{actual.month}-{actual.day}")
        if fiesta:
            print(f"  Fiesta fija: {fiesta.get('nombre')}")
        print()
        actual += timedelta(days=1)
