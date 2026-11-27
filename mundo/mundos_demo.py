"""Mundos visibles de la demo (el organismo SÍ puede verlos).

Mundo 1: la situación nueva que dispara el aprendizaje (fijo, para
         que el aprendizaje sea comparable entre ejecuciones).
Camino rápido: un mundo GENERADO ALEATORIAMENTE en cada ejecución.
         Nadie puede decir que estaba amañado: ni el organismo ni
         el operador lo han visto antes. Garantías del generador:
         siempre tiene solución Y la línea recta siempre falla.
"""

import random
from collections import deque

MUNDO_1 = """\
#########
#S.T..G.#
#.......#
#..T....#
#.......#
#########
"""


def _resoluble(celdas, inicio, meta, alto, ancho):
    """BFS interno del generador: ¿hay camino evitando muros y trampas?"""
    frente = deque([inicio])
    vistos = {inicio}
    while frente:
        f, c = frente.popleft()
        if (f, c) == meta:
            return True
        for df, dc in ((-1, 0), (1, 0), (0, 1), (0, -1)):
            sig = (f + df, c + dc)
            # Los bordes son muro real: el camino no puede salir del mundo
            if (sig[0] <= 0 or sig[0] >= alto - 1
                    or sig[1] <= 0 or sig[1] >= ancho - 1):
                continue
            if ((sig == meta or celdas.get(sig, ".") == ".")
                    and sig not in vistos):
                vistos.add(sig)
                frente.append(sig)
    return False


def mundo_rapido_aleatorio(semilla=None):
    """Genera un mundo inédito para el camino rápido.

    Garantías:
      - S en (1,1), G en la misma fila al otro lado.
      - La fila 1 entre S y G tiene al menos un obstáculo:
        ir recto SIEMPRE falla (la habilidad debe saber navegar).
      - Existe al menos un camino seguro (resoluble por BFS).
    """
    rng = random.Random(semilla)
    alto, ancho = 6, 9
    inicio, meta = (1, 1), (1, 7)
    while True:
        celdas = {inicio: "S", meta: "G"}
        libres = [(f, c) for f in range(1, alto - 1) for c in range(1, ancho - 1)
                  if (f, c) not in (inicio, meta)]
        rng.shuffle(libres)
        n_muros = rng.randint(2, 4)
        for celda in libres[:n_muros]:
            celdas[celda] = "#"
        for celda in libres[n_muros:n_muros + rng.randint(3, 5)]:
            celdas[celda] = "T"
        # Condición 1: la recta está bloqueada
        recta_bloqueada = any(celdas.get((1, c)) in ("#", "T")
                              for c in range(2, 7))
        # Condición 2: hay camino seguro
        if recta_bloqueada and _resoluble(celdas, inicio, meta, alto, ancho):
            break
    filas = []
    for f in range(alto):
        fila = ""
        for c in range(ancho):
            if f == 0 or f == alto - 1 or c == 0 or c == ancho - 1:
                fila += "#"
            else:
                fila += celdas.get((f, c), ".")
        filas.append(fila)
    return "\n".join(filas) + "\n"
