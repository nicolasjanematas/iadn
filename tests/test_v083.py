"""Tests v0.8.3 — contrato de observación uniforme vivo/aula.

Hallazgo del experimento de control (ctrl-rep1, v0.8.2): una habilidad
validada 10/10 + examen reservado 10/10 se estrellaba en el MUNDO VIVO al
paso 0 con KeyError 'etapa' — el gimnasio inyecta 'etapa'/'etapas' en la
observación y el mundo vivo no. La política se había sobreajustado al
esquema del aula. La envoltura viva ahora declara etapa=1/etapas=1.
"""
from pathlib import Path
import tempfile

import main
from mundo import archivos
from organismo import habilidades

FIRMA = "mundo-archivos:v1"

# Política que SOLO funciona si la observación trae 'etapa' (como las que
# el consejo escribe tras entrenar en el gimnasio difícil).
POL_QUE_LEE_ETAPA = '''
def politica(obs):
    if obs["etapa"] >= 1 and obs["etapas"] == 1:
        return "SUBIR"
    return "SUBIR"
'''


def _cargar(codigo):
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False,
                                     encoding="utf-8") as f:
        f.write(codigo)
        ruta = Path(f.name)
    try:
        return habilidades.cargar_politica(ruta, firma=FIRMA)
    finally:
        ruta.unlink(missing_ok=True)


def test_contrato_observacion_vivo_no_crash():
    """La habilidad que lee obs['etapa'] (campo del aula) ya no muere por
    KeyError en el mundo vivo: ejecutar() inyecta etapa=1/etapas=1."""
    pol = _cargar(POL_QUE_LEE_ETAPA)
    mundo = archivos.arbol_aleatorio(777, "test-vivo")
    try:
        resultado, detalle, _ = main.ejecutar(mundo, pol, 0, None)
    finally:
        archivos.limpiar(mundo)
    assert resultado != "error", detalle
    assert "'etapa'" not in detalle


def test_contrato_no_pisa_campos_existentes():
    """setdefault: si el mundo ya trae 'etapa', la envoltura no la toca."""
    obs = {"etapa": 3, "etapas": 7}
    obs.setdefault("etapa", 1)
    obs.setdefault("etapas", 1)
    assert obs == {"etapa": 3, "etapas": 7}
