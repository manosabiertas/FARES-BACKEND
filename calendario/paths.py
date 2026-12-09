"""Rutas de datos del calendario litúrgico, todas relativas a este paquete."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
LECTURAS_DIR = DATA_DIR / "contemplaciones_por_fecha"  # un JSON por día (salida del scraper)
CONTEMPLACIONES_JSON = DATA_DIR / "contemplaciones.json"
CONTEMPLACIONES_CICLO_JSON = DATA_DIR / "contemplaciones_ciclo.json"
CONTEMPLACIONES_TIEMPO_JSON = DATA_DIR / "contemplaciones_tiempo_liturgico.json"
GOSPEL_INDEX_JSON = DATA_DIR / "gospel_index.json"
FIESTAS_FIJAS_JSON = DATA_DIR / "fiestas_fijas.json"
LOG_404 = DATA_DIR / "log_404.txt"

DIST_DIR = BASE_DIR / "dist"
IDS_JSON = DIST_DIR / "ids.json"  # resultado final: fecha -> contemplaciones
