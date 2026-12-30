"""HABILIDADES — el genoma del organismo.

Una habilidad es CÓDIGO (auditable, versionable), no pesos.
Ciclo de vida: SOÑADA → CANDIDATA → VALIDADA → (DEGRADADA).
En v0.1: el planificador la escribe, Pepito Grillo la revisa,
la batería congelada la valida, y Git la versiona.
"""

import copy
import json
import subprocess
from collections import deque
from pathlib import Path

import config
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


def con_memoria_de_trabajo(pol):
    """v0.8 — MEMORIA DE TRABAJO DEL ORGANISMO (lección de la auditoría
    externa post-gym2-v072: el techo de 7/10 NO era la capacidad del
    modelo, era la observación: 'visitados' mide TODO el episodio, y una
    política que filtra candidatos contra él llega a la etapa 2 sin
    directorios 'nuevos' que probar — muere en la raíz por el detector
    de ciclos aunque el modelo sea perfecto). El harness inyecta en la
    observación lo que la política necesita para decidir:

      'visitados_etapa' — directorios pisados en la ETAPA actual
                          (se reinicia al cambiar la pista y al volver
                          a pasos == 0: nuevo episodio).
      'archivos_vistos' — archivos VISIBLES vistos en la etapa actual.

    VERIFICADO en v0.8: con esta envoltura la política experta (registrar
    cada ruta vista y navegar directamente por ella) puntúa 10/10 DOS
    veces seguidas en el gimnasio2.
    CORREGIDO en v0.9.4: durante meses este docstring afirmó que "una DFS
    exhaustiva SIN más muere SIEMPRE en los árboles anchos — el detector
    de ciclos mata al volver por 6ª vez a un directorio, y DFS vuelve a
    la raíz una vez por hijo". La medición estaba rota: la política de
    prueba comparaba e["tipo"] == "directorio" y el mundo emite "dir"
    (hallazgo de la auditoría externa), así que la "DFS" devolvía SUBIR
    siempre y moría en la raíz. Con el string corregido, la DFS de 7
    líneas + envoltura resuelve 10/10 (máx 67 pasos). La envoltura sigue
    siendo necesaria — sin ella la política suspendería por KeyError en
    obs["visitados_etapa"] (brazo A) — pero la "lección contraintuitiva"
    era un artefacto del typo, no del gimnasio. La cláusula 'SIN ESTADO'
    del contrato se retira en v0.8: la memoria la pone el organismo, no
    la política."""
    est = {"pista": None, "pisados": set(), "archivos": set()}

    def envuelta(obs):
        if obs.get("pasos", 0) == 0:            # episodio nuevo
            est["pista"], est["pisados"], est["archivos"] = None, set(), set()
        if est["pista"] != obs.get("pista"):    # etapa nueva
            est["pista"] = obs.get("pista")
            est["pisados"], est["archivos"] = set(), set()
        est["pisados"].add(obs.get("aqui"))
        for e in obs.get("entradas", []):
            if e.get("tipo") == "archivo" and not e.get("oculto"):
                est["archivos"].add(e["ruta"])
        obs = dict(obs)   # la envoltura NO muta la observación del mundo
        obs["visitados_etapa"] = sorted(est["pisados"])
        obs["archivos_vistos"] = sorted(est["archivos"])
        return pol(obs)
    return envuelta


def con_organo(percibir, pol):
    """v0.9 — ÓRGANO DE PERCEPCIÓN: la pareja percibir/política que el
    CONSEJO escribe. El harness posee el dict `estado` (se vacía al
    reiniciar 'pasos' a 0: cada episodio empieza con memoria limpia, como
    una sesión de psicología experimental), inyecta una COPIA de la
    observación y solo la observación aumentada llega a la política.
    El organismo decide QUÉ recordar y CÓMO llamarlo; la jaula decide
    que no haya memoria por ninguna otra vía."""
    estado = {}

    def envuelta(obs):
        if obs.get("pasos", 0) == 0:   # episodio nuevo: memoria del harness
            estado.clear()
        obs_aum = percibir(copy.deepcopy(obs), estado)
        if not isinstance(obs_aum, dict):
            obs_aum = obs
        return pol(obs_aum)
    return envuelta


def cargar_politica(ruta: Path, firma: str = None):
    """Carga una habilidad en su jaula: primero Pepito Grillo (mecánico),
    luego exec con builtins reducidos. Devuelve la función politica.
    v0.8: en mundos de archivos la política sale envuelta en la memoria
    de trabajo del organismo (misma ejecución en smoke, gimnasio y
    replay: si la puerta replay compilara sin la envoltura, una política
    escrita contra 'visitados_etapa' suspendería injustamente)."""
    codigo = ruta.read_text(encoding="utf-8")
    autorizado, motivos = nucleo.pepito_grillo(codigo)
    if not autorizado:
        raise nucleo.ViolacionLineaRoja(
            "Pepito Grillo vetó la habilidad: " + "; ".join(motivos))
    namespace = {"__builtins__": BUILTINS_SEGUROS, "deque": deque}
    exec(compile(codigo, str(ruta), "exec"), namespace)
    pol = namespace["politica"]
    if firma == "mundo-archivos:v1":
        # v0.9 — tres brazos del experimento de memoria (config):
        #   A: ORGANOS=False, MEMORIA_MANUAL=False → política desnuda
        #   B: ORGANOS=False, MEMORIA_MANUAL=True  → memoria del harness
        #      v0.8 (comportamiento idéntico a v0.8.3)
        #   C: ORGANOS=True, MEMORIA_MANUAL=False → memoria ESCRITA POR
        #      EL CONSEJO (percibir+política, un solo artefacto).
        if getattr(config, "ORGANOS", False):
            return con_organo(namespace["percibir"], pol)
        if getattr(config, "MEMORIA_MANUAL", True):
            return con_memoria_de_trabajo(pol)
    return pol


def _leer_registro():
    if not RUTA_REGISTRO.exists():
        return {}
    # utf-8-sig: tolera BOM (un editor humano o PowerShell 5.1 pueden
    # dejárselo al registro; json.loads con utf-8 estricto estallaba).
    return json.loads(RUTA_REGISTRO.read_text(encoding="utf-8-sig"))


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
    """Cada cambio del genoma queda versionado. Si no hay repo git, se anota.
    v0.8: 'git add' acotado a la biblioteca de habilidades (auditoría: el
    add -A de la raíz arrastraba memoria/, logs y claves locales al commit
    del genoma)."""
    try:
        raiz = RUTA_BIBLIOTECA.parent.parent
        biblioteca = str(RUTA_BIBLIOTECA.relative_to(raiz))
        subprocess.run(["git", "add", biblioteca], cwd=raiz, check=True,
                       capture_output=True)
        subprocess.run(["git", "commit", "-m", mensaje], cwd=raiz, check=True,
                       capture_output=True)
        print(f"  [git] {mensaje}")
    except Exception:
        print("  [git] (sin repo git local: la habilidad queda guardada en disco)")
