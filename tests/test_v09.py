"""Batería v0.9 — ÓRGANOS DE PERCEPCIÓN (experimento de memoria propia).

Verifica el contrato percibir(obs, estado) + politica(obs):
  * la jaula veta la memoria clandestina (atributos de función) SIEMPRE
  * con ORGANOS=on Pepito exige percibir en el artefacto
  * el harness posee el dict estado y lo vacía por episodio (pasos==0)
  * percibir no muta la observación cruda del mundo
  * la TUBERÍA funciona: el par de referencia aprueba el gimnasio2 10/10
    (misma estrategia que la memoria manual v0.8, escrita como órgano)
  * la ablación es limpia: brazo A (desnudo) no inyecta nada; el
    comportamiento por defecto sigue siendo idéntico a v0.8.3
"""
from pathlib import Path

import pytest

import config
import main
from harness import gimnasio2, nucleo
from organismo import consejo, habilidades

FIRMA = "mundo-archivos:v1"

POL_QUE_LEE_MEMORIA = '''
def politica(obs):
    _ = obs["visitados_etapa"]
    return "SUBIR"
'''

OBS_MIN = {"pasos": 1, "pista": "gato", "aqui": "/dir1",
           "entradas": [], "visitados": []}


def _cargar(tmp_path, codigo, nombre="h.py"):
    ruta = tmp_path / nombre
    ruta.write_text(codigo, encoding="utf-8")
    return habilidades.cargar_politica(ruta, firma=FIRMA)


# ---------------------------------------------------------------------------
# Jaula: memoria clandestina y contrato de percibir
# ---------------------------------------------------------------------------

def test_pepito_veta_memoria_clandestina_en_politica():
    codigo = 'def politica(obs):\n    politica._pista = obs["pista"]\n    return "SUBIR"\n'
    ok, motivos = nucleo.pepito_grillo(codigo)
    assert not ok
    assert any("memoria clandestina" in m for m in motivos)


def test_pepito_veta_memoria_clandestina_en_percibir():
    codigo = ('def percibir(obs, estado):\n    percibir._n = 1\n'
              '    return obs\n\ndef politica(obs):\n    return "SUBIR"\n')
    ok, motivos = nucleo.pepito_grillo(codigo)
    assert not ok
    assert any("memoria clandestina" in m for m in motivos)


def test_pepito_exige_percibir_con_organos(monkeypatch):
    monkeypatch.setattr(config, "ORGANOS", True)
    solo_politica = 'def politica(obs):\n    return "SUBIR"\n'
    ok, motivos = nucleo.pepito_grillo(solo_politica)
    assert not ok
    assert any("percibir" in m for m in motivos)
    # el par de referencia sí pasa la jaula con ORGANOS activo
    ok2, motivos2 = nucleo.pepito_grillo(consejo._MOCK_ORGANO_ARCHIVOS)
    assert ok2, motivos2


# ---------------------------------------------------------------------------
# Envoltura con_organo: estado del harness, reset por episodio
# ---------------------------------------------------------------------------

def test_con_organo_resetea_estado_por_episodio():
    visto = []

    def percibir(obs, estado):
        estado["n"] = estado.get("n", 0) + 1
        visto.append(estado["n"])
        obs["n"] = estado["n"]
        return obs

    env = habilidades.con_organo(percibir, lambda o: o["n"])
    env({"pasos": 0})   # episodio 1, paso 1
    env({"pasos": 1})   # episodio 1, paso 2
    env({"pasos": 0})   # episodio 2, paso 1: la memoria se vacía
    assert visto == [1, 2, 1]


def test_con_organo_no_muta_obs_cruda():
    def percibir(obs, estado):
        obs["clandestina"] = 1     # la mutación cae sobre la COPIA
        return obs

    env = habilidades.con_organo(percibir, lambda o: "X")
    original = {"pasos": 0, "pista": "gato"}
    env(original)
    assert "clandestina" not in original


def test_con_organo_tolerante_si_percibir_no_devuelve_dict():
    env = habilidades.con_organo(lambda o, e: None, lambda o: "OK")
    assert env({"pasos": 0}) == "OK"


# ---------------------------------------------------------------------------
# Tubería completa: par de referencia aprueba el gimnasio2 (10/10)
# ---------------------------------------------------------------------------

def test_organo_referencia_aprueba_gimnasio2(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "ORGANOS", True)
    pol = _cargar(tmp_path, consejo._MOCK_ORGANO_ARCHIVOS)
    ganadas, fallos = 0, []
    for semilla in gimnasio2.SEMILLAS:
        inf = gimnasio2._ejecutar(FIRMA, semilla, pol)
        if inf["ok"]:
            ganadas += 1
        else:
            fallos.append(f"{semilla}: {inf['resultado']} — {inf['detalle']}")
    assert ganadas == len(gimnasio2.SEMILLAS), "; ".join(fallos)


# ---------------------------------------------------------------------------
# Ablation limpia: brazo A desnudo / por defecto = v0.8.3
# ---------------------------------------------------------------------------

def test_brazo_A_carga_politica_desnuda(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "ORGANOS", False)
    monkeypatch.setattr(config, "MEMORIA_MANUAL", False)
    pol = _cargar(tmp_path, POL_QUE_LEE_MEMORIA)
    with pytest.raises(KeyError):
        pol(dict(OBS_MIN))   # sin envoltura: no existe 'visitados_etapa'
    assert "visitados_etapa" not in OBS_MIN


def test_memoria_manual_sigue_activa_por_defecto(tmp_path):
    # sin tocar flags: ORGANOS=False, MEMORIA_MANUAL=True (v0.8.3)
    pol = _cargar(tmp_path, POL_QUE_LEE_MEMORIA)
    pol(dict(OBS_MIN))     # la envoltura inyecta: no hay KeyError
    assert "visitados_etapa" not in OBS_MIN   # ni muta la obs del mundo


# ---------------------------------------------------------------------------
# Consejo: mock entrega el par, y la descripción no regala la solución
# ---------------------------------------------------------------------------

def test_planificador_mock_entrega_par_con_organos(monkeypatch):
    monkeypatch.setattr(consejo, "MOCK", True)
    monkeypatch.setattr(config, "ORGANOS", True)
    codigo = consejo.planificador_propone("", [], firma=FIRMA)
    assert "def percibir(" in codigo
    assert "def politica(" in codigo
    ok, motivos = nucleo.pepito_grillo(codigo)
    assert ok, motivos


def test_habilidad_heredada_ilegal_no_cae(monkeypatch, tmp_path):
    """v0.9: una habilidad validada HEREDADA que viola el contrato actual
    (p. ej. sin percibir con ORGANOS activo) se registra y devuelve None:
    el organismo empieza de cero en vez de caerse con un traceback
    (encontrado en la verificación real: brazos que heredaban la
    habilidad validada del brazo anterior)."""
    monkeypatch.setattr(main.nucleo, "RUTA_MEMORIA", tmp_path)
    registro = main.nucleo.Registro()
    monkeypatch.setattr(config, "ORGANOS", True)
    monkeypatch.setattr(config, "MEMORIA_MANUAL", False)
    heredada = tmp_path / "explorar_archivos_v9.py"
    heredada.write_text(consejo._MOCK_DFS_ARCHIVOS, encoding="utf-8")
    assert main._politica_validada_o_nada(heredada, FIRMA, registro) is None
    legal = tmp_path / "organo.py"
    legal.write_text(consejo._MOCK_ORGANO_ARCHIVOS, encoding="utf-8")
    assert main._politica_validada_o_nada(legal, FIRMA, registro) is not None


def test_planificador_mock_avanza_con_retro_del_smoke(monkeypatch):
    """v0.9: con el temario vacío el mock entrega la ingenua; el crash del
    smoke (retro) debe hacerle entregar la que resuelve — sin esto, un
    árbol limpio repetía la ingenua para siempre."""
    monkeypatch.setattr(consejo, "MOCK", True)
    monkeypatch.setattr(config, "ORGANOS", False)
    ingenua = consejo.planificador_propone("", [], firma=FIRMA)
    assert 'obs["pista"]' not in ingenua          # la greedy no lee la pista
    retro = [{"resultado": "reflejo", "pasos": 0, "detalle": "x",
              "trayectoria": [], "semilla": 1}]
    experta = consejo.planificador_propone("", [], firma=FIRMA, retro=retro)
    assert 'obs["pista"]' in experta              # la DFS sí


def test_descripcion_gym2_sin_solucion_con_organos(monkeypatch):
    monkeypatch.setattr(config, "ORGANOS", True)
    d = consejo.descripcion_gimnasio2(FIRMA)
    assert "visitados_etapa" not in d
    assert "archivos_vistos" not in d
    assert "ATAJO DE LA ETAPA 2" not in d
    assert "percibir" in d          # el contrato y el PROBLEMA sí
    assert "el estado entre pasos" in d or "estado" in d
    # regresión: con ORGANOS off la solución v0.8 sigue en la descripción
    monkeypatch.setattr(config, "ORGANOS", False)
    d2 = consejo.descripcion_gimnasio2(FIRMA)
    assert "visitados_etapa" in d2
    assert "ATAJO DE LA ETAPA 2" in d2


def test_prompt_planificador_lleva_contrato_con_organos(monkeypatch):
    monkeypatch.setattr(config, "ORGANOS", True)
    prompt = consejo._prompt_planificador("desc", [], FIRMA)
    assert "percibir(obs, estado)" in prompt
    assert "PROHIBIDO guardar nada en atributos" in prompt
    # y sin ORGANOS el prompt clásico no se contamina
    monkeypatch.setattr(config, "ORGANOS", False)
    prompt2 = consejo._prompt_planificador("desc", [], FIRMA)
    assert "percibir(obs, estado)" not in prompt2
