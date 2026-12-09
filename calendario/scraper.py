"""
Scraper de las lecturas diarias (fuente de verdad del calendario litúrgico).

Fuente: https://www.aciprensa.com/calendario/AAAA-MM-DD, que desde 2026 redirige a
EWTN News (https://www.ewtnnews.com/es/our-faith/daily-readings?date=AAAA-MM-DD).
Se consulta directamente la URL de EWTN; se puede cambiar con la variable de
entorno CALENDARIO_FUENTE_URL (debe contener "{fecha}").

Cada día se guarda en data/contemplaciones_por_fecha/AAAA-MM-DD.json con el formato:
    {"fecha": ..., "color": ..., "lecturas": [{"titulo", "lecturaNombre",
     "lecturaNombreNormalizado", "versos": [{"numero", "verso"}]}]}
"""

import os
import re
import time
import json
from datetime import date, timedelta

import requests
from bs4 import BeautifulSoup

from .paths import LECTURAS_DIR, LOG_404

FUENTE_URL = os.getenv(
    "CALENDARIO_FUENTE_URL",
    "https://www.ewtnnews.com/es/our-faith/daily-readings?date={fecha}",
)
PAUSA_SEGUNDOS = 0.5  # entre requests, para no saturar la fuente
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; calendario-liturgico/1.0)"}

ABREVIATURAS = {
    'Génesis': 'Gn', 'Éxodo': 'Ex', 'Levítico': 'Lv', 'Números': 'Nm', 'Deuteronomio': 'Dt',
    'Josué': 'Jos', 'Jueces': 'Jue', 'Rut': 'Rut', 'Samuel': '1Sam', 'Reyes': '1Re',
    'Crónicas': '1Cr', 'Esdras': 'Esd', 'Nehemías': 'Neh', 'Tobías': 'Tb', 'Judit': 'Jdt',
    'Ester': 'Est', 'Macabeos': '1Mac', 'Job': 'Job', 'Salmo': 'Sal', 'Salmos': 'Sal',
    'Proverbios': 'Prov', 'Eclesiastés': 'Ecl', 'Cantar de los Cantares': 'Cant',
    'Sabiduría': 'Sab', 'Eclesiástico': 'Eclo', 'Isaías': 'Is', 'Jeremías': 'Jer',
    'Lamentaciones': 'Lam', 'Baruc': 'Bar', 'Ezequiel': 'Ez', 'Daniel': 'Dn',
    'Oseas': 'Os', 'Joel': 'Jl', 'Amós': 'Am', 'Abdías': 'Abd', 'Jonás': 'Jon',
    'Miqueas': 'Mi', 'Nahúm': 'Nah', 'Habacuc': 'Hab', 'Sofonías': 'Sof', 'Ageo': 'Ag',
    'Zacarías': 'Zac', 'Malaquías': 'Mal', 'Mateo': 'Mt', 'Marcos': 'Mc', 'Lucas': 'Lc',
    'Juan': 'Jn', 'Hechos': 'Hch', 'Romanos': 'Rom', 'Corintios': '1Cor', 'Gálatas': 'Gal',
    'Efesios': 'Ef', 'Filipenses': 'Flp', 'Colosenses': 'Col', 'Tesalonicenses': '1Tes',
    'Timoteo': '1Tim', 'Tito': 'Tit', 'Filemón': 'Flm', 'Hebreos': 'Heb', 'Santiago': 'Stg',
    'Pedro': '1Pe', 'Judas': 'Jud', 'Apocalipsis': 'Ap',
}


def normalizar_cita(cita: str) -> str:
    """'Juan 10:11-18' -> 'Jn10,11-18' (clave usada en gospel_index.json)."""
    cita = cita.replace(':', ',').replace('–', '-').replace('—', '-')
    partes = cita.split()
    if not partes:
        return ''
    libro = partes[0]
    resto = ' '.join(partes[1:])
    for nombre, abrev in ABREVIATURAS.items():
        if cita.startswith(nombre):
            libro = abrev
            resto = cita[len(nombre):].strip()
            break
    resto = re.sub(r'\s+', '', resto)
    return f"{libro}{resto}"


def parsear_lecturas(html: str) -> list:
    """Extrae las lecturas de la página de EWTN. Lista vacía si el día no está publicado."""
    soup = BeautifulSoup(html, 'html.parser')
    lecturas = []
    for h2 in soup.find_all('h2'):
        bloque = h2.parent
        ref = bloque.find('span', class_='scripture-ref')
        if not ref:
            continue
        lectura_nombre = ref.get_text(' ', strip=True)
        versos = []
        for p in bloque.find_all('p'):
            sup = p.find('sup')
            if not sup:
                continue
            numero = sup.get_text(strip=True)
            sup.extract()
            versos.append({'numero': numero, 'verso': ' '.join(p.stripped_strings)})
        lecturas.append({
            'titulo': h2.get_text(strip=True),
            'lecturaNombre': lectura_nombre,
            'lecturaNombreNormalizado': normalizar_cita(lectura_nombre),
            'versos': versos,
        })
    return lecturas


def obtener_lecturas(fecha: date, session: requests.Session | None = None) -> dict | None:
    """Descarga un día. Devuelve None si la fuente no tiene lecturas para esa fecha."""
    fecha_str = fecha.isoformat()
    http = session or requests
    resp = http.get(FUENTE_URL.format(fecha=fecha_str), headers=HEADERS, timeout=30)
    if resp.status_code == 404:
        return None
    resp.raise_for_status()
    lecturas = parsear_lecturas(resp.text)
    if not lecturas:
        return None
    # La fuente actual no publica el color litúrgico.
    return {'fecha': fecha_str, 'color': None, 'lecturas': lecturas}


def ruta_dia(fecha: date):
    return LECTURAS_DIR / f"{fecha.isoformat()}.json"


def guardar(resultado: dict):
    LECTURAS_DIR.mkdir(parents=True, exist_ok=True)
    path = LECTURAS_DIR / f"{resultado['fecha']}.json"
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(resultado, f, ensure_ascii=False, indent=2)
    return path


def ultima_fecha_descargada() -> date | None:
    fechas = []
    for p in LECTURAS_DIR.glob('*.json'):
        try:
            fechas.append(date.fromisoformat(p.stem))
        except ValueError:
            pass
    return max(fechas) if fechas else None


def descargar(desde: date, hasta: date | None = None, forzar: bool = False,
              max_faltantes: int = 3) -> dict:
    """
    Descarga las lecturas día por día a partir de `desde`.

    - Con `hasta`: recorre todo el rango; los días sin datos quedan en log_404.txt.
      Volver a ejecutar el mismo rango reintenta solo los faltantes.
    - Sin `hasta`: avanza hasta encontrar `max_faltantes` días seguidos sin
      publicar (fin de lo que la fuente tiene disponible).
    - Los días ya descargados se omiten salvo que `forzar` sea True.
    """
    resumen = {'descargados': 0, 'omitidos': 0, 'faltantes': [], 'errores': []}
    racha = []  # días consecutivos sin datos (o con error)
    actual = desde
    session = requests.Session()

    while hasta is None or actual <= hasta:
        if not forzar and ruta_dia(actual).exists():
            resumen['omitidos'] += 1
            racha = []
            actual += timedelta(days=1)
            continue
        try:
            resultado = obtener_lecturas(actual, session)
        except requests.RequestException as e:
            print(f"  ✗ {actual}: error {e}")
            resumen['errores'].append(actual.isoformat())
            racha.append(actual.isoformat())
        else:
            if resultado:
                guardar(resultado)
                resumen['descargados'] += 1
                racha = []
                print(f"  ✓ {actual}: {len(resultado['lecturas'])} lecturas")
            else:
                print(f"  - {actual}: sin lecturas publicadas")
                resumen['faltantes'].append(actual.isoformat())
                racha.append(actual.isoformat())
        if hasta is None and len(racha) >= max_faltantes:
            # La racha final es el "futuro" aún no publicado, no son faltantes.
            for clave in ('faltantes', 'errores'):
                resumen[clave] = [d for d in resumen[clave] if d not in racha]
            print(f"  {max_faltantes} días seguidos sin datos: fin de lo publicado.")
            break
        actual += timedelta(days=1)
        time.sleep(PAUSA_SEGUNDOS)

    pendientes = resumen['faltantes'] + resumen['errores']
    if pendientes:
        LOG_404.parent.mkdir(parents=True, exist_ok=True)
        LOG_404.write_text('\n'.join(pendientes) + '\n', encoding='utf-8')
    elif LOG_404.exists():
        LOG_404.unlink()
    return resumen
