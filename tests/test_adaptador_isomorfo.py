"""Tests del adaptador isomorfo (examen v2.1, IADN).

El contrato que protege:
  1. Una política CANÓNICA envuelta debe ROMPERSE mecánicamente (KeyError):
     el mundo isomorfo no puede aprobarse recitando código memorizado.
  2. Una política reescrita en vocabulario ISOMORFO, envuelta, debe ejecutar
     intacta: la capacidad real se transfiere aunque cambie el vocabulario.
  3. El juez no se toca: los informes y el puntuado salen del gimnasio
     canónico (firma "mundo-archivos:v1").
"""

from pathlib import Path

import config
config.ORGANOS = True
config.MEMORIA_MANUAL = False

from harness import gimnasio2, gimnasio3
from organismo import habilidades
from experimentos import adaptador_isomorfo as iso

CAMPEONA = Path(__file__).resolve().parent.parent / "experimentos" / "campeonas_r7s.py"


def _campeona_r12s():
    """Fuente canónica de la campeona R12S (10/10 en v0.9.3)."""
    ruta = Path(__file__).resolve().parent.parent / "experimentos" / "_campeona_r12s.py"
    if not ruta.exists():
        import pytest
        pytest.skip("coloca la campeona R12S en experimentos/_campeona_r12s.py")
    return ruta


def test_campeona_canonica_desnuda_10_10():
    pol = habilidades.cargar_politica(_campeona_r12s(), firma="mundo-archivos:v1")
    p, t, _ = gimnasio2.entrenar(pol, "mundo-archivos:v1")
    assert (p, t) == (10, 10)


def test_campeona_canonica_envuelta_falla_mecanicamente():
    pol = habilidades.cargar_politica(_campeona_r12s(), firma="mundo-archivos:v1")
    p, t, informes = gimnasio2.entrenar(iso.envolver(pol), "mundo-archivos:v1")
    assert p == 0
    detalles = " ".join(i["detalle"] for i in informes)
    assert "excepción" in detalles        # KeyError de la interfaz renombrada


def test_campeona_isomorfa_envuelta_10_10_ambos_gimnasios():
    import tempfile
    fuente_iso = iso.fuente_a_isomorfa(_campeona_r12s().read_text(encoding="utf-8"))
    tmp = Path(tempfile.mkdtemp(prefix="iadn-test-iso-")) / "campeona_iso.py"
    tmp.write_text(fuente_iso, encoding="utf-8")
    pol = habilidades.cargar_politica(tmp, firma="mundo-archivos:v1")
    p2, t2, _ = gimnasio2.entrenar(iso.envolver(pol), "mundo-archivos:v1")
    p3, t3, _ = gimnasio3.entrenar(iso.envolver(pol), "mundo-archivos:v1")
    assert (p2, t2) == (10, 10)
    assert (p3, t3) == (10, 10)


def test_traduccion_de_acciones():
    assert iso.accion_a_canonica("ABRIR:dir7") == "ENTRAR:dir7"
    assert iso.accion_a_canonica("MARCAR:doc1.txt") == "SEÑALAR:doc1.txt"
    assert iso.accion_a_canonica("RETROCEDER") == "SUBIR"
    assert iso.accion_a_canonica("ENTRAR:dir7") == "ENTRAR:dir7"  # ya canónica
    assert iso.accion_a_canonica(None) is None


def test_obs_renombrada_sin_tocar_la_original():
    obs = {"aqui": "/", "entradas": [], "visitados": [], "etapa": 1, "otro": 5}
    iso_obs = iso.obs_a_isomorfo(obs)
    assert "contenido" in iso_obs and "entradas" not in iso_obs
    assert iso_obs["huellas"] == [] and iso_obs["fase"] == 1
    assert "entradas" in obs and "visitados" in obs  # la original intacta


def test_fuente_no_toca_nombres_compuestos():
    fuente = 'o["visitados_etapa"] = set()\netapa_actual = 1\no["etapa"] = 2'
    out = iso.fuente_a_isomorfa(fuente)
    assert "visitados_etapa" in out          # nombre interno compuesto: intacto
    assert "etapa_actual" in out
    assert 'o["fase"] = 2' in out            # clave de interfaz: renombrada
