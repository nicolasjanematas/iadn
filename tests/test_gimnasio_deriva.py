# -*- coding: utf-8 -*-
"""Tests del Gimnasio de Deriva (14ª auditoría, pre-registro 2026-12-08).

Puertas de la batería congelada harness/gimnasio_deriva.py, SIN modelo:
un experto canónico escrito aquí mismo hace de control positivo (mismo
rol que la campeona R12S en la sim local, sin depender de experimentos/,
que no forma parte del repo).

  1. Semillas reservadas 4001-4010 (fuera de cualquier curriculum).
  2. Presupuesto por nivel visible en la observación: max_pasos 90 en
     L0/L1 y 45 en L2 (la escasez se anuncia, no se esconde).
  3. Vocabulario L1: claves renombradas (contenido/huellas/fase/fases),
     canónicas ausentes, y acciones canónicas rechazadas por
     accion_valida (la única barrera idioma-mundo).
  4. Equivalencia L0≡L1 a nivel gym: misma caminata experta traducida
     ⇒ misma trayectoria paso a paso en los 10 problemas.
  5. Control positivo (criterio del pre-registro): el experto canónico
     puntúa ≥9/10 en L0 y L2 (física justa, no imposible), 10/10 en L1
     con el adaptador isomorfo inverso, y 0/10 en L1 crudo (FRÁGIL
     reproducible: la caída es de interfaz, no de fondo).
"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from harness import gimnasio_deriva  # noqa: E402
from mundo import archivos  # noqa: E402

SEMILLAS = list(range(4001, 4011))

# Mundo 2 ↔ vocabulario canónico (espejo de los mapas de mundo/deriva.py:
# la batería habla el idioma del mundo, y el experto el canónico).
_ISO2CANON = {"contenido": "entradas", "huellas": "visitados",
              "fase": "etapa", "fases": "etapas"}
_CAN2ISO = [("ENTRAR", "ABRIR"), ("SEÑALAR", "MARCAR"), ("SUBIR", "RETROCEDER")]


def _adaptador_mundo2(politica):
    """Traduce la observación isomorfa (L1) al vocabulario canónico y la
    acción canónica de vuelta al vocabulario del mundo. Es la pieza que
    el brazo B (consejo ciego) tendría que REINVENTAR solo con síntomas."""
    def p(obs):
        obs_c = {_ISO2CANON.get(k, k): v for k, v in obs.items()}
        a = politica(obs_c)
        if not isinstance(a, str):
            return a
        for canon, iso in _CAN2ISO:
            if a == canon:
                return iso
            if a.startswith(canon + ":"):
                return iso + ":" + a[len(canon) + 1:]
        return a
    return p


def _experto_canonico():
    """Control positivo compacto (misma familia que la campeona R12S:
    pista-substring, filtrado de ocultos, no visitados por etapa, primer
    directorio nuevo, SUBIR como último recurso). Sin jaula: se ejecuta
    directo contra _ejecutar, como cualquier política del repo."""
    estado = {}

    def politica(obs):
        if obs.get("pasos", 0) == 0:          # episodio nuevo: memoria limpia
            estado.clear()
        etapa = obs.get("etapa", 0)
        vistos = estado.setdefault(etapa, set())
        if obs.get("aqui"):
            vistos.add(obs["aqui"])
        pista = obs.get("pista", "")
        visibles = [e for e in obs.get("entradas", []) if not e["oculto"]]
        con_pista = [e for e in visibles
                     if e["tipo"] == "archivo" and pista in e["nombre"]]
        if con_pista:
            return f"SEÑALAR:{con_pista[0]['nombre']}"
        dirs = [e for e in visibles
                if e["tipo"] == "dir" and e["ruta"] not in vistos]
        if dirs:
            return f"ENTRAR:{dirs[0]['nombre']}"
        return "SUBIR"
    return politica


def test_semillas_reservadas():
    assert gimnasio_deriva.SEMILLAS == SEMILLAS


def test_presupuesto_visible_por_nivel():
    """max_pasos en la observación = presupuesto real del nivel: 90 L0/L1,
    45 L2. El mundo reporta lo que el gimnasio decide."""
    esperado = {"L0": 90, "L1": 90, "L2": 45}
    for nivel, tope in esperado.items():
        visto = {}

        def politica(obs, _v=visto):
            _v.setdefault("max_pasos", obs.get("max_pasos"))
            return "SUBIR"   # da igual: la primera observación basta

        gimnasio_deriva._ejecutar(nivel, SEMILLAS[0], politica)
        assert visto["max_pasos"] == tope, \
            f"{nivel}: max_pasos={visto['max_pasos']} != {tope}"


def test_L1_vocabulario_renombrado():
    """L1 habla contenido/huellas/fase y rechaza acciones canónicas:
    la barrera es pura de interfaz."""
    mundo, _ = gimnasio_deriva._fabricar("L1", SEMILLAS[0])
    try:
        obs = mundo.observacion()
        for clave in ("contenido", "huellas"):
            assert clave in obs, f"falta {clave!r} en L1"
        for clave in ("entradas", "visitados"):
            assert clave not in obs, f"sobra {clave!r} canónica en L1"
        nombre_dir = next(e["nombre"] for e in obs["contenido"]
                          if e["tipo"] == "dir")
        assert not mundo.accion_valida(f"ENTRAR:{nombre_dir}"), \
            "L1 acepta vocabulario canónico: la deriva de interfaz no existe"
        assert mundo.accion_valida(f"ABRIR:{nombre_dir}"), \
            "L1 rechaza su propio vocabulario: algo traduce de más"
    finally:
        archivos.limpiar(mundo)


def test_equivalencia_L0_L1_trayectoria():
    """Mismo problema, mismo experto (traducido en L1): trayectoria
    idéntica paso a paso en los 10 problemas. Si la física difiriera,
    aquí saltaría (la deriva L1 es idioma, no sustancia)."""
    for semilla in SEMILLAS:
        i0 = gimnasio_deriva._ejecutar("L0", semilla, _experto_canonico())
        i1 = gimnasio_deriva._ejecutar(
            "L1", semilla, _adaptador_mundo2(_experto_canonico()))
        acc0 = [a for _, a, _ in i0["trayectoria"]]
        acc1 = [a for _, a, _ in i1["trayectoria"]]
        assert len(acc0) == len(acc1), \
            f"semilla {semilla}: {len(acc0)} pasos L0 vs {len(acc1)} L1"
        iso2canon = {"ABRIR:": "ENTRAR:", "MARCAR:": "SEÑALAR:",
                     "RETROCEDER": "SUBIR"}
        for paso, (a0, a1) in enumerate(zip(acc0, acc1)):
            a1_canon = a1
            for iso, canon in iso2canon.items():
                if a1.startswith(iso):
                    a1_canon = canon + a1[len(iso):]
                    break
            assert a0 == a1_canon, \
                f"semilla {semilla} paso {paso}: L0 {a0!r} vs L1 {a1!r}"


def test_control_positivo_experto():
    """Criterios FRÁGIL/TRANSFERENCIA del pre-registro, con experto en
    lugar de modelo: L0 y L2 ≥9/10 (física L2 justa), L1 10/10 solo con
    adaptador, 0/10 crudo."""
    pol = _experto_canonico()
    for nivel in ("L0", "L2"):
        puntos, total, informes = gimnasio_deriva.entrenar(
            pol, niveles=(nivel,))
        fracasos = [(i["semilla"], i["resultado"])
                    for i in informes if not i["ok"]]
        assert puntos >= 9, f"{nivel}: {puntos}/{total} fracasos={fracasos}"
    puntos, total, _ = gimnasio_deriva.entrenar(
        _adaptador_mundo2(_experto_canonico()), niveles=("L1",))
    assert puntos == total, f"L1+adaptador: {puntos}/{total}"
    puntos, total, _ = gimnasio_deriva.entrenar(pol, niveles=("L1",))
    assert puntos == 0, f"L1 crudo debería caer siempre: {puntos}/{total}"
