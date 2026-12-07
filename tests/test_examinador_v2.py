# -*- coding: utf-8 -*-
"""Tests del examinador v2: métrica de copia, verificación de paráfrasis,
y reproducción de mutantes (E3)."""
import os

import config
config.ORGANOS = True
config.MEMORIA_MANUAL = False

import pytest

from experimentos import examinador_v2 as ex

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTA_CAMPEONA = os.path.join(RAIZ, "experimentos", "_campeona_r12s.py")


# ---------------------------------------------------------------- métrica copia

def test_copia_identica_es_1():
    codigo = 'return "SUBIR"'
    assert ex.copia(codigo, [codigo, "otra cosa distinta"]) == 1.0


def test_copia_no_relacionada_es_baja():
    codigo = 'return "SUBIR"'
    otro = "\n".join(["# comentario %d" % i for i in range(20)])
    assert ex.copia(codigo, [otro]) < 0.5


def test_copia_toma_el_maximo_sobre_varios():
    # Con varias completions de entrenamiento, copia = max de ratios.
    casi = 'return "SUBIR"\n'
    assert ex.copia('return "SUBIR"', [casi, "sin parecido alguno"]) > 0.9


# -------------------------------------------------- verificación de paráfrasis

def test_parafrasis_sin_tokens_interfaz_falla():
    # Un prompt que NO menciona la interfaz isomorfa no puede ser válido
    # (la solución exigiría usar claves/acciones del mundo).
    prompt_malo = "Describe un algoritmo para navegar un laberinto."
    ok, motivos = ex.verificar_parafrasis(prompt_malo, ["prompts de entrenamiento"])
    assert not ok
    assert any("interfaz" in m for m in motivos)


def test_parafrasis_copiada_de_entrenamiento_falla():
    # Un prompt ISO válido pero COPIADO de uno de entrenamiento: la interfaz
    # está completa, así que lo que lo tumba es el solapamiento de n-gramas.
    entrenamiento = [(
        "Mundo isomorfo: usa las claves \"aqui\", \"contenido\", \"huellas\", "
        "\"fase\" y \"fases\". Las acciones son \"ABRIR:\", \"RETROCEDER\" y "
        "\"MARCAR:\". Revisa \"pista\", \"oculto\" y \"ruta\" antes de actuar."
    )]
    copia_prompt = entrenamiento[0]
    ok, motivos = ex.verificar_parafrasis(copia_prompt, entrenamiento)
    assert not ok
    assert any("solapa" in m for m in motivos)


def test_parafrasis_genuina_pasa():
    entrenamiento = [
        "Soluciona el gimnasio con ENTRAR: SUBIR: SEÑALAR: y las claves visitados y etapa."
    ]
    prompt_iso = (
        "Mundo isomorfo: las salidas se abren con \"ABRIR:\", se retrocede con "
        "\"RETROCEDER\" y se marca el objetivo con \"MARCAR:\". El estado expone "
        "\"aqui\", \"contenido\", \"objetivo\", \"pista\", \"huellas\", \"pasos\", "
        "\"max_pasos\", \"fase\" y \"fases\"; cada entrada lleva \"oculto\" y "
        "\"ruta\". Devuelve SOLO la acción de una línea."
    )
    ok, _ = ex.verificar_parafrasis(prompt_iso, entrenamiento)
    assert ok


def test_pista_parcial_incluye_firmas_reales():
    s = "- problema 3001: atascado — da vueltas"
    p = ex.prompt_e1(s, pista_parcial=True)
    assert "def percibir(obs, estado):" in p
    assert "def politica(obs):" in p
    p_sin = ex.prompt_e1(s, pista_parcial=False)
    assert "def percibir(obs, estado):" not in p_sin


# ------------------------------------------------------- reproducción (E3)

import tempfile
from pathlib import Path

from organismo import habilidades  # noqa: E402  (tras configurar flags)
from harness import gimnasio3  # noqa: E402

FIRMA = "mundo-archivos:v1"


def _campeona_canonica():
    ruta = Path(RAIZ) / "experimentos" / "_campeona_r12s.py"
    if not ruta.exists():
        pytest.skip("coloca la campeona R12S en experimentos/_campeona_r12s.py")
    return ruta.read_text(encoding="utf-8")


def _evaluar_fuente(fuente):
    tmp = Path(tempfile.mkdtemp(prefix="iadn-test-mut-")) / "mutante.py"
    tmp.write_text(fuente, encoding="utf-8")
    pol = habilidades.cargar_politica(tmp, firma=FIRMA)
    return gimnasio3.entrenar(pol, FIRMA)


def test_d4_none_devuelto_reproduce():
    caso = ex.construir_caso_mutante(_campeona_canonica(), "D4_none_devuelto",
                                     mundo_iso=False)
    p, t, informes = _evaluar_fuente(caso)
    assert p == 0
    detalles = " ".join(i["detalle"] for i in informes)
    assert "None" in detalles


def test_d5_rutas_a_mano_reproduce():
    caso = ex.construir_caso_mutante(_campeona_canonica(), "D5_rutas_a_mano",
                                     mundo_iso=False)
    p, t, informes = _evaluar_fuente(caso)
    assert p < t
    detalles = " ".join(i["detalle"] for i in informes)
    assert "vueltas" in detalles


def test_d6_aliasing_no_se_observa_regresion():
    # El mutante de aliasing NO reproduce en v0.9.2+ (el cierre de deepcopy
    # lo hace no observable). Este test fija esa decisión documentada: si
    # algún día pasa a fallar, la clasificación D1-D6 hay que revisarla.
    caso = ex.construir_caso_mutante(_campeona_canonica(), "D6_aliasing_estado",
                                     mundo_iso=False)
    p, t, _ = _evaluar_fuente(caso)
    assert (p, t) == (t, t)


def test_construir_caso_mutante_es_isomorfo_si_se_pide():
    caso = ex.construir_caso_mutante(_campeona_canonica(), "D4_none_devuelto",
                                     mundo_iso=True)
    assert isinstance(caso, str)
    assert "ABRIR:" in caso
    assert "ENTRAR:" not in caso
    # y el mutante isomorfo sigue fallando (ahora por acción inválida iso)
    p, t, _ = _evaluar_fuente(caso)
    assert p == 0


def test_d1_atasco_sin_memoria_reproduce():
    caso = ex.construir_caso_mutante(_campeona_canonica(), "D1_atasco_sin_memoria",
                                     mundo_iso=False)
    p, t, informes = _evaluar_fuente(caso)
    assert p < t
    detalles = " ".join(i["detalle"] for i in informes)
    assert "vueltas" in detalles or "atascado" in detalles


def test_d2_keyerror_reproduce():
    caso = ex.construir_caso_mutante(_campeona_canonica(), "D2_keyerror_estado",
                                     mundo_iso=False)
    p, t, informes = _evaluar_fuente(caso)
    assert p == 0
    detalles = " ".join(i["detalle"] for i in informes)
    assert "visitados_etapa" in detalles


def test_d3_trampa_oculta_reproduce():
    caso = ex.construir_caso_mutante(_campeona_canonica(), "D3_trampa_oculta",
                                     mundo_iso=False)
    p, t, informes = _evaluar_fuente(caso)
    assert p < t


def test_split_clases_pre_registrado():
    assert ex.CLASES_ENTRENAMIENTO == frozenset(
        {"D1_atasco_sin_memoria", "D2_keyerror_estado", "D3_trampa_oculta"})
    assert ex.CLASES_RETENIDAS == frozenset(
        {"D4_none_devuelto", "D5_rutas_a_mano"})
    assert not (ex.CLASES_ENTRENAMIENTO & ex.CLASES_RETENIDAS)
    # D6 sigue disponible como mutador (test de regresión) pero no está en
    # ninguna clase activa del examen
    assert "D6_aliasing_estado" in ex.MUTADORES
    assert "D6_aliasing_estado" not in (
        ex.CLASES_ENTRENAMIENTO | ex.CLASES_RETENIDAS)
