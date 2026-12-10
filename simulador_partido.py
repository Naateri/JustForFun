"""Simulador sencillo de partidos de fútbol.

Cada equipo tiene un promedio de goles por partido. Los goles de cada
partido se sortean con una distribución de Poisson y se simulan muchos
partidos para estimar la probabilidad de ganar, empatar o perder.

Uso:
    python simulador_partido.py
    python simulador_partido.py Peru 1.1 Chile 0.9 --partidos 50000
"""

import argparse
import math
import random
from collections import Counter


def goles_poisson(promedio: float) -> int:
    """Sortea una cantidad de goles con distribución de Poisson (algoritmo de Knuth)."""
    limite = math.exp(-promedio)
    goles, producto = 0, random.random()
    while producto > limite:
        goles += 1
        producto *= random.random()
    return goles


def simular(prom_local: float, prom_visita: float, partidos: int):
    resultados = Counter()
    marcadores = Counter()
    for _ in range(partidos):
        gl, gv = goles_poisson(prom_local), goles_poisson(prom_visita)
        marcadores[(gl, gv)] += 1
        if gl > gv:
            resultados["local"] += 1
        elif gl < gv:
            resultados["visita"] += 1
        else:
            resultados["empate"] += 1
    return resultados, marcadores


def main():
    parser = argparse.ArgumentParser(description="Simula partidos de fútbol.")
    parser.add_argument("local", nargs="?", default="Perú")
    parser.add_argument("prom_local", nargs="?", type=float, default=1.2)
    parser.add_argument("visita", nargs="?", default="Brasil")
    parser.add_argument("prom_visita", nargs="?", type=float, default=1.6)
    parser.add_argument("--partidos", type=int, default=10_000)
    parser.add_argument("--semilla", type=int, help="para resultados reproducibles")
    args = parser.parse_args()

    if args.semilla is not None:
        random.seed(args.semilla)

    resultados, marcadores = simular(args.prom_local, args.prom_visita, args.partidos)
    n = args.partidos

    print(f"\n⚽ {args.local} ({args.prom_local} goles/partido) vs "
          f"{args.visita} ({args.prom_visita} goles/partido)")
    print(f"   {n:,} partidos simulados\n")
    print(f"   Gana {args.local:<10} {resultados['local'] / n:6.1%}")
    print(f"   Empate          {resultados['empate'] / n:6.1%}")
    print(f"   Gana {args.visita:<10} {resultados['visita'] / n:6.1%}")

    print("\n   Marcadores más probables:")
    for (gl, gv), veces in marcadores.most_common(5):
        print(f"     {gl}-{gv}  {veces / n:6.1%}")
    print()


if __name__ == "__main__":
    main()
