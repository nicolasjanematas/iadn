"""HABILIDADES — el genoma del organismo.

Una habilidad es CÓDIGO (auditable, versionable), no pesos.
Ciclo de vida: SOÑADA → CANDIDATA → VALIDADA → (DEGRADADA).
En v0.1: el planificador la escribe, Pepito Grillo la revisa,
la batería congelada la valida, y Git la versiona.
"""

import json
import subprocess
from collections import deque
from pathlib import Path

from harness import nucleo

RUTA_BIBLIOTECA = Path(__file__).parent / "habilidades"
RUTA_REGISTRO = RUTA_BIBLIOTECA / "registro.json"

# Builtins seguros: la habilidad vive en un namespace sin acceso a nada
# peligroso. `deque` viene pre-inyectada (los imports están prohibidos).
def _import_seguro(nombre, *args, **kwargs):
    """__import__ enjaulado: solo los módulos de la lista blanca del harness."""
    if nombre in ("collections", "math"):
        return __import__(nombre, *args, **kwargs)
    raise ImportError(f"módulo prohibido por el harness: {nombre}")


BUILTINS_SEGUROS = {
    "__import__": _import_seguro,
    "len": len, "range": range, "min": min, "max": max, "abs": abs,
    "sum": sum, "enumerate": enumerate, "zip": zip, "sorted": sorted,
    "list": list, "dict": dict, "set": set, "tuple": tuple,
    "any": any, "all": all, "isinstance": isinstance, "int": int,
    "float": float, "str": str, "bool": bool, "print": lambda *a, **k: None,
    # Excepciones de std: sin ellas ni siquiera se puede escribir un
    # try/except en la jaula (v0.7: el mock por etapas lo necesita y
    # cualquier política robusta también). Capturar errores no otorga
    # ningún poder fuera de la jaula.
    "Exception": Exception, "AttributeError": AttributeError,
    "ValueError": ValueError, "TypeError": TypeError, "KeyError": KeyError,
    "IndexError": IndexError, "StopIteration": StopIteration,
}


def cargar_politica(ruta: Path):
    """Carga una habilidad en su jaula: primero Pepito Grillo (mecánico),
    luego exec con builtins reducidos. Devuelve la función politica."""
    codigo = ruta.read_text(encoding="utf-8")
    autorizado, motivos = nucleo.pepito_grillo(codigo)
    if not autorizado:
        raise nucleo.ViolacionLineaRoja(
            "Pepito Grillo vetó la habilidad: " + "; ".join(motivos))
    namespace = {"__builtins__": BUILTINS_SEGUROS, "deque": deque}
    exec(compile(codigo, str(ruta), "exec"), namespace)
    return namespace["politica"]


def _leer_registro():
    if not RUTA_REGISTRO.exists():
        return {}
    return json.loads(RUTA_REGISTRO.read_text(encoding="utf-8"))


def _escribir_registro(datos):
    RUTA_BIBLIOTECA.mkdir(exist_ok=True)
    RUTA_REGISTRO.write_text(json.dumps(datos, indent=2, ensure_ascii=False))


# Nombre de habilidad por firma de contexto: el genoma de cada mundo
# crece por separado (una firma, una viva).
SLUGS = {
    "mundo-rejilla:v1": "navegar-rejilla",
    "mundo-archivos:v1": "explorar-archivos",
}


def _slug(firma: str) -> str:
    if firma not in SLUGS:
        raise nucleo.ViolacionLineaRoja(
            f"firma de contexto desconocida para el genoma: {firma}")
    return SLUGS[firma]


def habilidad_validada(firma: str):
    """¿Existe ya una habilidad VALIDADA para esta firma de contexto?
    El registro puede apuntar a un archivo borrado (copia parcial, limpieza
    manual): una validación sin su código no es validación."""
    for nombre, info in _leer_registro().items():
        if info["firma"] == firma and info["estado"] == "VALIDADA":
            ruta = RUTA_BIBLIOTECA / info["archivo"]
            if ruta.exists():
                return ruta
    return None


def guardar_candidata(codigo: str, firma: str, version: int):
    """Una habilidad nueva nace como CANDIDATA: informa, nunca se fía."""
    RUTA_BIBLIOTECA.mkdir(exist_ok=True)
    slug = _slug(firma)
    archivo = f"{slug.replace('-', '_')}_v{version}.py"
    (RUTA_BIBLIOTECA / archivo).write_text(codigo, encoding="utf-8")
    datos = _leer_registro()
    datos[f"{slug}-v{version}"] = {
        "firma": firma, "archivo": archivo, "estado": "CANDIDATA"}
    _escribir_registro(datos)
    return RUTA_BIBLIOTECA / archivo, version


def marcar_validada(firma: str, version: int):
    slug = _slug(firma)
    datos = _leer_registro()
    datos[f"{slug}-v{version}"]["estado"] = "VALIDADA"
    _escribir_registro(datos)
    _commit_git(f"Habilidad VALIDADA por la batería: {slug} v{version}")


def degradar_anteriores(firma: str, salvo_version: int):
    """Una habilidad nueva VALIDADA reemplaza a las anteriores de su firma:
    pasan a DEGRADADA (el ciclo de vida lo prevé; v0.2 lo ejecuta).
    El genoma no acumula versiones vivas duplicadas: una firma, una
    habilidad VALIDADA, las demás quedan como historia auditable."""
    archivo_nuevo = f"{_slug(firma).replace('-', '_')}_v{salvo_version}.py"
    datos = _leer_registro()
    cambiadas = []
    for nombre, info in datos.items():
        if (info["firma"] == firma and info["estado"] == "VALIDADA"
                and info["archivo"] != archivo_nuevo):
            info["estado"] = "DEGRADADA"
            cambiadas.append(nombre)
    if cambiadas:
        _escribir_registro(datos)
        _commit_git("Habilidades anteriores DEGRADADAS (reemplazadas por "
                    f"v{salvo_version}): {', '.join(cambiadas)}")


def proxima_version():
    return len(_leer_registro()) + 1


def _commit_git(mensaje: str):
    """Cada cambio del genoma queda versionado. Si no hay repo git, se anota."""
    try:
        raiz = RUTA_BIBLIOTECA.parent.parent
        subprocess.run(["git", "add", "-A"], cwd=raiz, check=True,
                       capture_output=True)
        subprocess.run(["git", "commit", "-m", mensaje], cwd=raiz, check=True,
                       capture_output=True)
        print(f"  [git] {mensaje}")
    except Exception:
        print("  [git] (sin repo git local: la habilidad queda guardada en disco)")
