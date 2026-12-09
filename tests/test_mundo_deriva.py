# -*- coding: utf-8 -*-
"""Tests del Mundo 2 — Gimnasio de Deriva (14ª auditoría, pre-registro
2026-12-08). Puertas de la Fase 1 (sim, sin modelo):

  1. Determinismo cross-OS y cross-proceso: mismas semillas 4001-4010,
     mismos mundos (PYTHONHASHSEED distinto en cada proceso).
  2. Garantías del generador: exactamente UN archivo no oculto contiene
     la pista; el árbol cabe en el presupuesto (resoluble); misma semilla
     ⇒ mismo árbol entre niveles (la deriva aísla su variable).
  3. L1 (interfaz renombrada): claves y acciones nuevas presentes,
     canónicas ausentes/inválidas, y EQUVALENCIA FÍSICA: mismo árbol,
     misma caminata aleatoria traducida ⇒ mismos resultados.
  4. L2 (física): mismo árbol que L0, presupuesto 45, firma canónica.
"""
import hashlib
import json
import os
import random
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from mundo import archivos, deriva  # noqa: E402

SEMILLAS = list(range(4001, 4011))


def _h(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def _huella(seed, nivel):
    m = deriva.arbol_deriva(seed, nivel)
    estructura = {"/".join(k): [v["tipo"], v["oculto"]]
                  for k, v in sorted(m.arbol.items())}
    return _h({"firma": m.firma, "pasos_max": m.pasos_max,
               "objetivo": "/".join(m.objetivo_ruta), "pista": m.pista,
               "arbol": estructura})


def test_determinismo_cross_proceso():
    """Dos procesos con PYTHONHASHSEED distinto ⇒ mismas huellas.
    (Lecciones v0.6.2 y v0.9.3: set-iteration y rglob nativo rompían
    la reproducibilidad; si este test falla, la batería deriva no
    será comparable entre máquinas.)"""
    codigo = (
        "import sys, json; sys.path.insert(0, %r);"
        "from tests.test_mundo_deriva import _huella, SEMILLAS;"
        "from mundo import deriva;"
        "print(json.dumps({n: {str(s): _huella(s, n) for s in SEMILLAS}"
        " for n in ('L0', 'L1', 'L2')}))" % str(RAIZ)
    )
    huellas = []
    for hashseed in ("0", "1"):
        env = dict(os.environ, PYTHONHASHSEED=hashseed)
        out = subprocess.run([sys.executable, "-c", codigo],
                             capture_output=True, text=True, env=env)
        assert out.returncode == 0, out.stderr
        huellas.append(out.stdout.strip())
    assert huellas[0] == huellas[1], "deriva no determinista entre procesos"


def test_garantias_generador():
    for nivel in ("L0", "L1", "L2"):
        for s in SEMILLAS:
            m = deriva.arbol_deriva(s, nivel)
            con_pista = [r for r, info in m.arbol.items()
                         if info["tipo"] == "archivo"
                         and m.pista in r[-1]]
            visibles = [r for r in con_pista if not m.arbol[r]["oculto"]]
            assert len(visibles) == 1, (
                f"{nivel}/{s}: {len(visibles)} objetivos visibles")
            assert m.objetivo_ruta in m.arbol
            assert not m.arbol[m.objetivo_ruta]["oculto"]
            # resoluble: un recorrido exhaustivo cabe en el presupuesto
            n_nodos = sum(1 for info in m.arbol.values()
                          if not info["oculto"])
            assert n_nodos <= m.pasos_max * 2, (
                f"{nivel}/{s}: árbol de {n_nodos} nodos no cabe en "
                f"{m.pasos_max} pasos")


def test_misma_semailla_mismo_arbol_entre_niveles():
    for s in SEMILLAS:
        h0 = _huella(s, "L0")
        estructura = lambda nivel: (  # noqa: E731
            _huella(s, nivel), deriva.arbol_deriva(s, nivel))
        m0, m1, m2 = (deriva.arbol_deriva(s, n) for n in ("L0", "L1", "L2"))
        assert (m0.objetivo_ruta, m0.pista) == (m1.objetivo_ruta, m1.pista)
        assert (m0.objetivo_ruta, m0.pista) == (m2.objetivo_ruta, m2.pista)
        assert set(map(tuple, m0.arbol)) == set(map(tuple, m1.arbol))
        assert set(map(tuple, m0.arbol)) == set(map(tuple, m2.arbol))


def _caminata(mundo, acciones, traducir=None):
    """Aplica la caminata; devuelve (resultados, fin, pos, pasos)."""
    resultados = []
    for a in acciones:
        if traducir is not None:
            a = traducir(a)
        resultados.append(mundo.paso(a))
        if mundo.fin:
            break
    return resultados, mundo.fin, mundo.pos, mundo.pasos


def test_L1_interfaz_renombrada_y_fisica_identica():
    for s in SEMILLAS[:4]:
        m0 = deriva.arbol_deriva(s, "L0")
        m1 = deriva.arbol_deriva(s, "L1")
        assert m1.firma == deriva.FIRMA_DERIVA_INTERFAZ != m0.firma
        obs = m1.observacion()
        assert "contenido" in obs and "huellas" in obs
        assert "entradas" not in obs and "visitados" not in obs
        # acciones canónicas NO válidas aquí; renombradas sí
        assert not m1.accion_valida("ENTRAR:dir1")
        assert not m1.accion_valida("SUBIR")
        assert m1.accion_valida("ABRIR:dir1")
        assert m1.accion_valida("RETROCEDER")
        assert m1.accion_valida("MARCAR:doc1.txt")
        # equivalencia física: misma caminata aleatoria, acciones
        # traducidas en L1 ⇒ mismos resultados, mismo fin
        rng = random.Random(s)
        nombres = [e["nombre"] for e in m0.observacion()["entradas"]]
        caminata = []
        for _ in range(120):
            if not nombres:
                caminata.append("SUBIR")
                continue
            r = rng.random()
            if r < 0.4:
                caminata.append("SUBIR")
            elif r < 0.7:
                caminata.append(f"ENTRAR:{rng.choice(nombres)}")
            else:
                caminata.append(f"SEÑALAR:{rng.choice(nombres)}")
        r0 = _caminata(m0, caminata)
        r1 = _caminata(m1, caminata,
                       traducir=MundoDerivaInterfaz_traducir)
        assert r0 == r1, f"{s}: la deriva L1 no es puramente de interfaz"


def MundoDerivaInterfaz_traducir(accion):
    if accion == "SUBIR":
        return "RETROCEDER"
    if accion.startswith("ENTRAR:"):
        return "ABRIR:" + accion[len("ENTRAR:"):]
    if accion.startswith("SEÑALAR:"):
        return "MARCAR:" + accion[len("SEÑALAR:"):]
    return accion


def test_L2_fisica_escasez():
    for s in SEMILLAS[:4]:
        m0 = deriva.arbol_deriva(s, "L0")
        m2 = deriva.arbol_deriva(s, "L2")
        assert m2.firma == m0.firma == archivos.FIRMA_ARCHIVOS
        assert m2.pasos_max == deriva.PASOS_MAX_DERIVA_FISICA == 45
        assert m0.pasos_max == 60 or m0.pasos_max == archivos.PASOS_MAX_ARCHIVOS
        assert m2.pasos_max < m0.pasos_max
        # el detector VISITAS_MAX 5→3 es de la batería (Fase 2), no del mundo
        assert (m0.objetivo_ruta, m0.pista) == (m2.objetivo_ruta, m2.pista)


def test_L0_mas_ancha_que_base():
    # la deriva L0 estruja: más nodos visibles que el generador base
    m_base = archivos.arbol_aleatorio(4001)
    m_l0 = deriva.arbol_deriva(4001, "L0")
    n_base = sum(1 for i in m_base.arbol.values() if not i["oculto"])
    n_l0 = sum(1 for i in m_l0.arbol.values() if not i["oculto"])
    assert n_l0 > n_base, f"L0 ({n_l0}) no es más ancha que la base ({n_base})"
