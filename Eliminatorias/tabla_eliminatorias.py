"""Simulación de la tabla completa de Eliminatorias (Python 3).

Lee los partidos ya jugados de games.csv, deduce qué partidos faltan
(todos contra todos, ida y vuelta: cada par local/visitante se juega una
sola vez) y simula los que faltan miles de veces.

Modelo: los goles de cada partido salen de una distribución de Poisson.
El promedio de goles depende de qué tanto ataca cada equipo, qué tanto
le hacen goles y de la ventaja de jugar de local, todo calculado a
partir de los partidos jugados.

Desempate: puntos, diferencia de goles, goles a favor y, si siguen
iguales, sorteo.

Uso:
    python tabla_eliminatorias.py
    python tabla_eliminatorias.py --simulaciones 50000 --directos 6 --repechaje 1
"""

import argparse
import csv
import math
import random
from collections import defaultdict
from itertools import permutations
from pathlib import Path

ARCHIVO_PARTIDOS = Path(__file__).with_name("games.csv")


def goles_poisson(promedio: float) -> int:
    """Sortea una cantidad de goles con distribución de Poisson (algoritmo de Knuth)."""
    limite = math.exp(-promedio)
    goles, producto = 0, random.random()
    while producto > limite:
        goles += 1
        producto *= random.random()
    return goles


def leer_partidos(archivo: Path):
    """Devuelve una lista de tuplas (local, goles_local, visita, goles_visita)."""
    partidos = []
    with open(archivo, newline="", encoding="utf-8") as f:
        for fila in csv.DictReader(f):
            if not fila.get("jugadorL"):  # filas vacías al final del archivo
                continue
            partidos.append((fila["jugadorL"], int(fila["golesL"]),
                             fila["jugadorV"], int(fila["golesV"])))
    return partidos


def avisar_nombres_raros(equipos, jugados):
    """Un nombre mal escrito ("Brasi") aparece como un equipo con casi ningún partido."""
    conteo = defaultdict(int)
    for local, _, visita, _ in jugados:
        conteo[local] += 1
        conteo[visita] += 1
    maximo = max(conteo.values())
    for e in equipos:
        if conteo[e] < maximo / 2:
            print(f"⚠️  '{e}' solo tiene {conteo[e]} partido(s): ¿nombre mal escrito en el CSV?")


def partidos_pendientes(equipos, jugados):
    ya_jugados = {(local, visita) for local, _, visita, _ in jugados}
    return [par for par in permutations(equipos, 2) if par not in ya_jugados]


def calcular_fuerzas(equipos, jugados):
    """Fuerza de ataque y de defensa de cada equipo, relativas al promedio (1.0 = promedio)."""
    goles_local = sum(gl for _, gl, _, _ in jugados)
    goles_visita = sum(gv for _, _, _, gv in jugados)
    n = len(jugados)
    prom_local, prom_visita = goles_local / n, goles_visita / n
    prom_equipo = (goles_local + goles_visita) / (2 * n)

    a_favor, en_contra, jugados_por = defaultdict(int), defaultdict(int), defaultdict(int)
    for local, gl, visita, gv in jugados:
        a_favor[local] += gl
        en_contra[local] += gv
        a_favor[visita] += gv
        en_contra[visita] += gl
        jugados_por[local] += 1
        jugados_por[visita] += 1

    ataque = {e: (a_favor[e] / jugados_por[e]) / prom_equipo for e in equipos}
    defensa = {e: (en_contra[e] / jugados_por[e]) / prom_equipo for e in equipos}
    return ataque, defensa, prom_local, prom_visita


def tabla_inicial(equipos, jugados):
    tabla = {e: {"pts": 0, "gf": 0, "gc": 0, "pj": 0} for e in equipos}
    for local, gl, visita, gv in jugados:
        sumar_resultado(tabla, local, gl, visita, gv)
    return tabla


def sumar_resultado(tabla, local, gl, visita, gv):
    tabla[local]["gf"] += gl
    tabla[local]["gc"] += gv
    tabla[visita]["gf"] += gv
    tabla[visita]["gc"] += gl
    tabla[local]["pj"] += 1
    tabla[visita]["pj"] += 1
    if gl > gv:
        tabla[local]["pts"] += 3
    elif gl < gv:
        tabla[visita]["pts"] += 3
    else:
        tabla[local]["pts"] += 1
        tabla[visita]["pts"] += 1


def ordenar(tabla):
    """Equipos de primero a último: puntos, diferencia de goles, goles a favor, sorteo."""
    return sorted(
        tabla,
        key=lambda e: (tabla[e]["pts"], tabla[e]["gf"] - tabla[e]["gc"],
                       tabla[e]["gf"], random.random()),
        reverse=True,
    )


def simular_torneo(base, pendientes, ataque, defensa, prom_local, prom_visita):
    tabla = {e: dict(stats) for e, stats in base.items()}
    for local, visita in pendientes:
        gl = goles_poisson(prom_local * ataque[local] * defensa[visita])
        gv = goles_poisson(prom_visita * ataque[visita] * defensa[local])
        sumar_resultado(tabla, local, gl, visita, gv)
    return tabla


def imprimir_tabla(titulo, tabla):
    print(f"\n{titulo}")
    print(f"  {'#':>2}  {'Equipo':<10} {'PJ':>3} {'Pts':>4} {'DG':>4} {'GF':>3}")
    for i, e in enumerate(ordenar(tabla), 1):
        s = tabla[e]
        print(f"  {i:>2}  {e:<10} {s['pj']:>3} {s['pts']:>4} {s['gf'] - s['gc']:>+4} {s['gf']:>3}")


def main():
    parser = argparse.ArgumentParser(description="Simula la tabla final de Eliminatorias.")
    parser.add_argument("--simulaciones", type=int, default=20_000)
    parser.add_argument("--directos", type=int, default=4,
                        help="cupos directos al Mundial (4 en el formato de 2018, 6 en el de 2026)")
    parser.add_argument("--repechaje", type=int, default=1, help="cupos de repechaje")
    parser.add_argument("--semilla", type=int, help="para resultados reproducibles")
    args = parser.parse_args()

    if args.semilla is not None:
        random.seed(args.semilla)

    jugados = leer_partidos(ARCHIVO_PARTIDOS)
    equipos = sorted({e for l, _, v, _ in jugados for e in (l, v)})
    avisar_nombres_raros(equipos, jugados)
    pendientes = partidos_pendientes(equipos, jugados)
    ataque, defensa, prom_local, prom_visita = calcular_fuerzas(equipos, jugados)
    base = tabla_inicial(equipos, jugados)

    imprimir_tabla(f"📋 Tabla actual ({len(jugados)} partidos jugados, "
                   f"{len(pendientes)} por jugar)", base)

    n_equipos = len(equipos)
    conteo_puestos = {e: [0] * n_equipos for e in equipos}
    suma_puntos = defaultdict(int)
    for _ in range(args.simulaciones):
        final = simular_torneo(base, pendientes, ataque, defensa, prom_local, prom_visita)
        for puesto, e in enumerate(ordenar(final)):
            conteo_puestos[e][puesto] += 1
            suma_puntos[e] += final[e]["pts"]

    n = args.simulaciones
    corte_repechaje = args.directos + args.repechaje
    orden = sorted(equipos, key=lambda e: suma_puntos[e], reverse=True)

    print(f"\n🎲 Resultado de {n:,} simulaciones")
    print(f"  {'Equipo':<10} {'Pts esp.':>8} {'Directo':>8} {'Repech.':>8} {'Afuera':>8}")
    for e in orden:
        c = conteo_puestos[e]
        directo = sum(c[:args.directos]) / n
        repechaje = sum(c[args.directos:corte_repechaje]) / n
        print(f"  {e:<10} {suma_puntos[e] / n:>8.1f} {directo:>8.1%} "
              f"{repechaje:>8.1%} {1 - directo - repechaje:>8.1%}")

    print("\n📊 Probabilidad de terminar en cada puesto")
    print("  " + " " * 10 + "".join(f"{p:>6}" for p in range(1, n_equipos + 1)))
    for e in orden:
        celdas = "".join(
            f"{c / n:>6.0%}" if c / n >= 0.005 else f"{'·':>6}" for c in conteo_puestos[e]
        )
        print(f"  {e:<10}{celdas}")
    print()


if __name__ == "__main__":
    main()
