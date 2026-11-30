"""Tests v0.8.2 — torneo de borradores, anclajes por firma, puntuador.

Auditoría externa (tercera): "Una revisión que empeora el resultado se
descarta sola. Es tu propia selección natural del manifiesto, y habría
salvado la réplica 2." Cada test reproduce aquí, en miniatura, un modo de
fracaso observado en las réplicas.
"""
from pathlib import Path

import pytest

import main
from harness import gimnasio2
from organismo import consejo, sueno

FIRMA = "mundo-archivos:v1"

CODIGO_BUENO = '''
def politica(obs):
    # BUENO: estrategia sana
    return None
'''

CODIGO_ROTO = '''
def politica(obs):
    # REVISADO: la "mejora" del Inquisidor rompe el código
    return inexistente()
'''


def _consejo_falso(monkeypatch, con_objeciones=True, arbitro_revisa=False):
    """Voces del consejo deterministicas: original BUENO, y si hay
    objeción, una revisión ROTA (la regresión que mató la réplica 2)."""
    llamadas = {"propone": 0}

    def planificador_propone(descripcion, fallos, firma=None, retro=None,
                             codigo_previo=None, critica=None,
                             historial=None, anterior=None, demos=None):
        llamadas["propone"] += 1
        if codigo_previo is None:
            return CODIGO_BUENO
        return CODIGO_ROTO

    monkeypatch.setattr(consejo, "planificador_propone", planificador_propone)
    monkeypatch.setattr(consejo, "lector_aporta",
                        lambda firma: "lecciones del temario")
    critica = ("1. objeción falsa: debería usar una variable que no existe"
               if con_objeciones else "sin objeciones")
    monkeypatch.setattr(consejo, "inquisidor_ataca",
                        lambda *a, **k: critica)
    monkeypatch.setattr(consejo, "senor_revisa",
                        lambda codigo, firma: "OK")
    veredicto = "REVISAR: cambia algo" if arbitro_revisa else "OK: pasar"
    monkeypatch.setattr(consejo, "arbitro_dictamina",
                        lambda *a, **k: veredicto)
    return llamadas


def _puntuador_prefiere_bueno(codigo: str) -> float:
    if "BUENO" in codigo:
        return 2.0
    return 1.0


def test_torneo_conserva_mejor_borrador(monkeypatch):
    """Réplica 2 en miniatura: el Inquisidor rompe el código bueno y el
    torneo devuelve el original."""
    monkeypatch.setattr(consejo.config, "CONSEJO_COMPLETO", True)
    _consejo_falso(monkeypatch, con_objeciones=True)
    codigo, acta = consejo.deliberar("desc", [], firma=FIRMA,
                                     puntuador=_puntuador_prefiere_bueno)
    assert "BUENO" in codigo
    voces = [voz for voz, _ in acta]
    assert "torneo" in voces
    assert any("original" in texto for _, texto in acta if _ == "torneo")


def test_torneo_sin_puntuador_mantiene_ultimo(monkeypatch):
    """Sin puntuador, comportamiento v0.8.1: se queda la última versión."""
    monkeypatch.setattr(consejo.config, "CONSEJO_COMPLETO", True)
    _consejo_falso(monkeypatch, con_objeciones=True)
    codigo, acta = consejo.deliberar("desc", [], firma=FIRMA)
    assert "REVISADO" in codigo
    assert "torneo" not in [voz for voz, _ in acta]


def test_torneo_empate_prefiere_original(monkeypatch):
    monkeypatch.setattr(consejo.config, "CONSEJO_COMPLETO", True)
    _consejo_falso(monkeypatch, con_objeciones=True)
    codigo, _ = consejo.deliberar("desc", [], firma=FIRMA,
                                  puntuador=lambda c: 1.0)
    assert "BUENO" in codigo


def test_torneo_todos_roto_conserva_ultimo(monkeypatch):
    """Si ningún borrador ejecuta (todo -inf), no hay torneo: decide el
    veto de Pepito como siempre (comportamiento mock/antiguo estable)."""
    monkeypatch.setattr(consejo.config, "CONSEJO_COMPLETO", True)
    _consejo_falso(monkeypatch, con_objeciones=True)
    codigo, acta = consejo.deliberar(
        "desc", [], firma=FIRMA, puntuador=lambda c: float("-inf"))
    assert "REVISADO" in codigo
    assert "torneo" not in [voz for voz, _ in acta]


def test_torneo_tres_borradores(monkeypatch):
    """Con Inquisidor Y Árbitro pidiendo revisión hay 3 borradores y gana
    el mejor aunque sea el primero."""
    monkeypatch.setattr(consejo.config, "CONSEJO_COMPLETO", True)
    _consejo_falso(monkeypatch, con_objeciones=True, arbitro_revisa=True)
    codigo, acta = consejo.deliberar("desc", [], firma=FIRMA,
                                     puntuador=_puntuador_prefiere_bueno)
    assert "BUENO" in codigo
    torneo = [t for v, t in acta if v == "torneo"]
    assert len(torneo) == 1 and "original" in torneo[0]
    assert "inquisidor" in torneo[0] and "arbitro" in torneo[0]


# ---------------------------------------------------------------------------
# Anclajes por firma (v0.8.2)
# ---------------------------------------------------------------------------

def test_anclaje_rejilla_no_vale_en_archivos():
    leccion = "nunca toques la trampa: rodea la meta por el norte"
    assert sueno._con_anclaje(leccion, "mundo-rejilla:v1")
    assert not sueno._con_anclaje(leccion, "mundo-archivos:v1")


def test_anclaje_archivos_no_vale_en_rejilla():
    leccion = "usa visitados_etapa y archivos_vistos para no repetir rutas"
    assert sueno._con_anclaje(leccion, "mundo-archivos:v1")
    assert not sueno._con_anclaje(leccion, "mundo-rejilla:v1")


def test_anclaje_generico_descartado_en_ambos():
    leccion = "mantén la calma y persevera ante la adversidad"
    assert not sueno._con_anclaje(leccion, "mundo-rejilla:v1")
    assert not sueno._con_anclaje(leccion, "mundo-archivos:v1")


def test_anclaje_firma_mixta_solo_comunes():
    assert sueno._con_anclaje("agotó los pasos de la etapa", None)
    assert not sueno._con_anclaje("cuidado con la trampa", None)


# ---------------------------------------------------------------------------
# Puntuador del torneo (main.py) contra el gimnasio real
# ---------------------------------------------------------------------------

CODIGO_VALIDO_MINIMO = '''
def politica(obs):
    return None
'''


def test_puntuador_mide_en_gimnasio_real():
    puntua = main._puntuador_borradores(gimnasio2, FIRMA, n=2)
    # código que compila y ejecuta puntúa (negativo o positivo, finito)
    p = puntua(CODIGO_VALIDO_MINIMO)
    assert p != float("-inf")
    # sintaxis rota: -inf
    assert puntua("def politica(:") == float("-inf")
    # código que la jaula veta: -inf, sin excepción
    assert puntua("import os\n" + CODIGO_VALIDO_MINIMO) == float("-inf")


@pytest.mark.parametrize("etiqueta", ["original", "inquisidor", "arbitro"])
def test_puntuador_etiquetas_no_requieren_nada(etiqueta):
    """El puntuador es puro: misma entrada, misma salida, sin estado."""
    puntua = main._puntuador_borradores(gimnasio2, FIRMA, n=1)
    a = puntua(CODIGO_VALIDO_MINIMO)
    b = puntua(CODIGO_VALIDO_MINIMO)
    assert a == b
