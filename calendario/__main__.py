"""
Herramientas del calendario litúrgico.

    python -m calendario estado
    python -m calendario actualizar [--hasta AAAA-MM-DD]
    python -m calendario descargar DESDE [HASTA] [--forzar]
    python -m calendario indice
    python -m calendario agrupar
    python -m calendario revisar [FECHA]
"""

import argparse
import json
import sys
from datetime import date, timedelta

from . import indice, scraper
from .revisar import revisar_semana
from .liturgia import ciclo_liturgico, tiempo_liturgico
from .paths import IDS_JSON, LECTURAS_DIR, LOG_404


def fecha(valor: str) -> date:
    try:
        return date.fromisoformat(valor)
    except ValueError:
        raise argparse.ArgumentTypeError(f"fecha inválida '{valor}', usar AAAA-MM-DD")


def imprimir_resumen(r: dict):
    print(f"\nDescargados: {r['descargados']} | ya existentes: {r['omitidos']} | "
          f"sin datos: {len(r['faltantes'])} | errores: {len(r['errores'])}")
    if r['faltantes'] or r['errores']:
        print(f"Pendientes registrados en {LOG_404} (se reintentan al volver a ejecutar).")


def cmd_estado(_args):
    hoy = date.today()
    ultima = scraper.ultima_fecha_descargada()
    total = len(list(LECTURAS_DIR.glob('*.json')))
    print(f"Hoy: {hoy} — ciclo {ciclo_liturgico(hoy)}, {tiempo_liturgico(hoy)}")
    print(f"Lecturas descargadas: {total} días, última: {ultima or '—'}")
    if ultima and ultima < hoy + timedelta(days=7):
        print("  ⚠ Quedan menos de 7 días cargados: ejecutar 'actualizar'.")
    if IDS_JSON.exists():
        ids = json.loads(IDS_JSON.read_text(encoding='utf-8'))
        fechas = sorted(f"{y}-{m}-{d}" for y, ms in ids.items() for m, ds in ms.items() for d in ds)
        if fechas:
            print(f"ids.json: {len(fechas)} días, de {fechas[0]} a {fechas[-1]}")
    else:
        print("ids.json: no generado")
    if LOG_404.exists():
        print(f"Pendientes de reintento: {len(LOG_404.read_text().split())} (ver {LOG_404})")


def cmd_descargar(args):
    if args.hasta and args.hasta < args.desde:
        sys.exit("HASTA debe ser posterior a DESDE")
    print(f"Descargando lecturas desde {args.desde} hasta {args.hasta or 'el último día publicado'}...")
    imprimir_resumen(scraper.descargar(args.desde, args.hasta, forzar=args.forzar))


def cmd_actualizar(args):
    ultima = scraper.ultima_fecha_descargada()
    desde = args.desde or (ultima + timedelta(days=1) if ultima else date.today())
    print(f"Descargando lecturas desde {desde} hasta {args.hasta or 'el último día publicado'}...")
    imprimir_resumen(scraper.descargar(desde, args.hasta))
    print("\nRegenerando índice...")
    indice.generar_ids()


def main(argv=None):
    parser = argparse.ArgumentParser(prog='python -m calendario',
                                     description='Herramientas del calendario litúrgico.')
    sub = parser.add_subparsers(dest='comando', required=True)

    sub.add_parser('estado', help='Muestra qué fechas hay cargadas').set_defaults(func=cmd_estado)

    p = sub.add_parser('actualizar',
                       help='Descarga los días nuevos desde el último cargado y regenera ids.json')
    p.add_argument('--desde', type=fecha, help='Por defecto: el día siguiente al último descargado')
    p.add_argument('--hasta', type=fecha, help='Por defecto: hasta el último día publicado por la fuente')
    p.set_defaults(func=cmd_actualizar)

    p = sub.add_parser('descargar', help='Descarga las lecturas de un rango de fechas')
    p.add_argument('desde', type=fecha)
    p.add_argument('hasta', type=fecha, nargs='?')
    p.add_argument('--forzar', action='store_true', help='Vuelve a descargar los días ya existentes')
    p.set_defaults(func=cmd_descargar)

    sub.add_parser('indice', help='Regenera dist/ids.json').set_defaults(
        func=lambda a: indice.generar_ids())
    sub.add_parser('agrupar', help='Regenera contemplaciones por ciclo y por tiempo litúrgico'
                   ).set_defaults(func=lambda a: indice.agrupar_contemplaciones())

    p = sub.add_parser('revisar', help='Revisa la semana (domingo a sábado) de una fecha')
    p.add_argument('fecha', type=fecha, nargs='?', default=date.today())
    p.set_defaults(func=lambda a: revisar_semana(a.fecha))

    args = parser.parse_args(argv)
    args.func(args)


if __name__ == '__main__':
    main()
