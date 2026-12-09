"""Cálculo del ciclo (A/B/C) y del tiempo litúrgico para una fecha."""

from datetime import date, timedelta


def domingo_de_pascua(y: int) -> date:
    """Computus (algoritmo de Meeus/Jones/Butcher)."""
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    dia = ((h + l - 7 * m + 114) % 31) + 1
    return date(y, mes, dia)


def primer_domingo_adviento(y: int) -> date:
    """Domingo entre el 27 de noviembre y el 3 de diciembre."""
    d = date(y, 11, 27)
    return d + timedelta(days=(6 - d.weekday()) % 7)


def bautismo_del_senor(y: int) -> date:
    """Domingo siguiente a la Epifanía (6 de enero)."""
    d = date(y, 1, 7)
    return d + timedelta(days=(6 - d.weekday()) % 7)


def ciclo_liturgico(fecha: date) -> str:
    """El año litúrgico empieza el 1er domingo de Adviento. Adviento 2022 -> ciclo A."""
    anio = fecha.year if fecha >= primer_domingo_adviento(fecha.year) else fecha.year - 1
    return 'ABC'[(anio - 2022) % 3]


def tiempo_liturgico(fecha: date) -> str:
    y = fecha.year
    pascua = domingo_de_pascua(y)
    navidad = date(y, 12, 24)
    if primer_domingo_adviento(y) <= fecha < navidad:
        return "Adviento"
    if fecha >= navidad or fecha <= bautismo_del_senor(y):
        return "Navidad"
    if fecha < pascua - timedelta(days=46):  # antes del Miércoles de Ceniza
        return "Tiempo Ordinario"
    if fecha < pascua - timedelta(days=3):  # antes del Jueves Santo
        return "Cuaresma"
    if fecha < pascua:
        return "Triduo Pascual"
    if fecha <= pascua + timedelta(days=49):  # hasta Pentecostés
        return "Pascua"
    return "Tiempo Ordinario"
