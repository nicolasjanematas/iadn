# -*- coding: utf-8 -*-
"""Test de determinismo cross-OS (v0.9.3).

Leccion del diagnostico 9/10 (Linux) vs 10/10 (Windows) con codigo
byte-identico: rglob() enumera en el orden nativo del sistema de ficheros
(B-tree aproximada en NTFS, hash de directorio en ext4), y ese orden
alimentaba rng.choice() en arbol_aleatorio() y en _fabricar_archivos().
El MISMO seed colocaba los objetivos de las etapas en directorios distintos
segun la plataforma y el gimnasio no era reproducible entre maquinas.

v0.9.3 ordena los candidatos antes de elegir (sorted(..., key=parts)).
Este test fija la huella esperada de los 10 mundos del gimnasio2
(semillas 2001-2010: objetivo de la etapa 1 + objetivo de la etapa 2,
que es la colocacion que rompia el segundo rglob). Si el ordenamiento
se pierde, el test falla; si se ejecuta en otra plataforma y falla,
el gym ha dejado de ser cross-OS.
"""
import hashlib
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from harness import gimnasio2  # noqa: E402
from mundo import archivos  # noqa: E402


def _h(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


# Huellas de referencia generadas con el arbol v0.9.3 (rglob ordenado).
# formato: [ruta_objetivo_a, pista_a, ruta_objetivo_b, pista_b]
REFERENCIA = {
    2001: "0ee08e23344633698c11db065ce9448317ef513e6256b78d5846009742e8d298",
    2002: "dd00a2879936b0542e8f0ad9648571e8bda149c12a0ff4fee22153eaa38ca01c",
    2003: "9529e23bea16edbb1b2a0b9e2073354e9025c356c389056ecd30fc481f36f750",
    2004: "6cd34513b676b385f240b745af304945cd8e837cbb91d9d6ea12f4806aceee4d",
    2005: "29eb447b89d757e20385e1149e4689675df548371c7610e969a706739c96ee13",
    2006: "e66c8882eb01a39e5a9f0eaf945e856b84c365874540e75ea9d2f30b5fafbd2e",
    2007: "d825ab0ffae49991f8105f23f30a9125352948d936cbd1ccfc512528b5ccf18d",
    2008: "5d39cab28bfde06cc362e6d73287a5ce0c02b38d7b1f2fe4da109136f6da6086",
    2009: "91ea0d200b75ffb6dc248a2f4b87db0b169babeddf335a69677a72660bd8157e",
    2010: "bb98376f0144e77de5ae5d3d093777065289cf80812a0c2162031b66ac6bb0c4",
}


def test_mundos_gimnasio2_reproducibles():
    for semilla in range(2001, 2011):
        mundo, plan = gimnasio2._fabricar_archivos(semilla)
        try:
            firma = [list(plan[0][0]), plan[0][1],
                     list(plan[1][0]), plan[1][1]]
            assert _h(firma) == REFERENCIA[semilla], (
                f"semilla {semilla}: el mundo fabricado no coincide con la "
                f"huella de referencia. Algun rglob() alimenta rng.choice() "
                f"sin ordenar: el gimnasio ha dejado de ser reproducible.")
        finally:
            archivos.limpiar(mundo)
