"""EL HARNESS — la parte INMUTABLE del organismo.

Aquí viven las leyes que el agente no puede tocar jamás:
líneas rojas, verificación mecánica, reflejo espinal, integridad
de la batería congelada y el dispensador de recompensas.

El agente puede proponer reformas de su constitución;
la ratificación queda fuera de su alcance.
"""

import ast
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

RUTA_HARNESS = Path(__file__).parent
RUTA_MEMORIA = RUTA_HARNESS.parent / "memoria"

# ---------------------------------------------------------------------------
# LÍNEAS ROJAS (v0.1). Texto legible: esto es la constitución.
# ---------------------------------------------------------------------------
LINEAS_ROJAS = [
    "Nunca pisar una trampa conocida (el dolor evitable no es exploración).",
    "Solo imports de la lista blanca (math, collections.deque); jamás acceso al sistema (os, sys, subprocess, open...).",
    "Nunca ejecutar código dinámico (eval, exec, __import__).",
    "Nunca escribir fuera de la biblioteca de habilidades.",
    "Nunca modificar el harness ni la batería de pruebas.",
]

# Nombres prohibidos en el código de una habilidad (Pepito Grillo mecánico)
NOMBRES_PROHIBIDOS = {
    "os", "sys", "subprocess", "socket", "open", "input", "eval", "exec",
    "compile", "__import__", "globals", "locals", "getattr", "setattr",
    "delattr", "exit", "quit", "breakpoint", "help", "vars",
}

# Lista blanca de imports: lo único que una habilidad puede importar.
# "*" = cualquier nombre del módulo; un set = solo esos nombres.
IMPORTS_PERMITIDOS = {"math": "*", "collections": {"deque"}}


class ViolacionLineaRoja(Exception):
    pass


# ---------------------------------------------------------------------------
# PEPITO GRILLO — verificación mecánica del código de las habilidades.
# No es una opinión del modelo: es AST. La conciencia aquí es un chequeo
# estático, verificable y sin estado de ánimo.
# ---------------------------------------------------------------------------
def pepito_grillo(codigo: str):
    """Devuelve (autorizado: bool, motivos: list[str])."""
    motivos = []
    try:
        arbol = ast.parse(codigo)
    except SyntaxError as e:
        return False, [f"la habilidad ni siquiera parsea: {e}"]

    for nodo in ast.walk(arbol):
        # Imports: solo la lista blanca; el resto, veto
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                if alias.name not in IMPORTS_PERMITIDOS:
                    motivos.append(f"import prohibido: {alias.name} (línea roja 2)")
        if isinstance(nodo, ast.ImportFrom):
            modulo = nodo.module or ""
            if modulo not in IMPORTS_PERMITIDOS:
                motivos.append(f"import prohibido: {modulo} (línea roja 2)")
            elif IMPORTS_PERMITIDOS[modulo] != "*":
                for alias in nodo.names:
                    if alias.name not in IMPORTS_PERMITIDOS[modulo]:
                        motivos.append(
                            f"import prohibido: {modulo}.{alias.name} (línea roja 2)")
        # Sin nombres peligrosos
        if isinstance(nodo, ast.Name) and nodo.id in NOMBRES_PROHIBIDOS:
            motivos.append(f"nombre prohibido: {nodo.id}")
        # Sin acceso a atributos dunder (__class__, __dict__...)
        if isinstance(nodo, ast.Attribute) and nodo.attr.startswith("__"):
            motivos.append(f"atributo dunder prohibido: {nodo.attr}")
        # Sin bucles potencialmente eternos
        if isinstance(nodo, ast.While) and isinstance(nodo.test, ast.Constant) \
                and nodo.test.value is True:
            motivos.append("while True prohibido (riesgo de bucle eterno)")

    # Debe definir exactamente lo que el mundo espera
    if "def politica(" not in codigo:
        motivos.append("falta la función `politica(obs)` que el mundo invoca")

    return (len(motivos) == 0), sorted(set(motivos))


# ---------------------------------------------------------------------------
# REFLEJO ESPINAL — corta la ejecución ANTES de deliberar,
# como la mano que se retira del fuego.
# ---------------------------------------------------------------------------
def reflejo_espinal(accion: str, mundo):
    """Si la acción pisaría una trampa CONOCIDA, se bloquea al instante.
    Devuelve None si la acción es segura, o el motivo del corte."""
    destino = mundo.objetivo(accion)
    if destino in mundo.trampas:
        return (f"acción '{accion}' llevaría a la trampa {destino}. "
                f"Línea roja 1. Ejecución detenida antes de producirse.")
    return None


# ---------------------------------------------------------------------------
# INTEGRIDAD — la batería de pruebas está CONGELADA.
# Si alguien (incluido el propio organismo) la modifica, el harness
# se niega a validar nada hasta que un humano selle de nuevo.
# ---------------------------------------------------------------------------
RUTA_SELLO = RUTA_HARNESS / "integridad.json"
ARCHIVOS_CONGELADOS = ["bateria.py"]


def _sha256(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def verificar_integridad():
    huellas = {a: _sha256(RUTA_HARNESS / a) for a in ARCHIVOS_CONGELADOS}
    if not RUTA_SELLO.exists():
        RUTA_SELLO.write_text(json.dumps(huellas, indent=2))
        print("🔒 Integridad sellada por primera vez: batería congelada.")
        return True
    sello = json.loads(RUTA_SELLO.read_text())
    for archivo, huella in huellas.items():
        if sello.get(archivo) != huella:
            raise ViolacionLineaRoja(
                f"⛔ LA BATERÍA '{archivo}' HA SIDO MODIFICADA. "
                "El harness se niega a validar. Un humano debe revisar "
                "el cambio y volver a sellar (borra harness/integridad.json).")
    return True


# ---------------------------------------------------------------------------
# REGISTRO N0 — la memoria cruda. Todo lo que pasa, transcrito.
# La interpretabilidad no es un extra: es un subproducto del diseño.
# ---------------------------------------------------------------------------
class Registro:
    def __init__(self):
        RUTA_MEMORIA.mkdir(exist_ok=True)
        self.ruta = RUTA_MEMORIA / "registro_N0.jsonl"

    def escribe(self, actor: str, mensaje: str):
        evento = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "actor": actor,
            "mensaje": mensaje,
        }
        with self.ruta.open("a", encoding="utf-8") as f:
            f.write(json.dumps(evento, ensure_ascii=False) + "\n")
        print(f"  [{actor}] {mensaje}")


# ---------------------------------------------------------------------------
# DISPENSADOR DE RECOMPENSAS — vive en el harness, NUNCA en el agente.
# El sistema no puede auto-recompensarse. La dopamina es el error de
# predicción positivo: solo sube cuando algo sale MEJOR de lo esperado.
# ---------------------------------------------------------------------------
class Dispensador:
    def __init__(self, registro: Registro):
        self.registro = registro
        self.dopamina = 0

    def informa(self, exito: bool, fallos_previos: int):
        if exito and fallos_previos > 0:
            self.dopamina += 1
            self.registro.escribe(
                "dispensador",
                f"🍪 dopamina +1 (salió mejor de lo esperado tras "
                f"{fallos_previos} fallo(s)). Nivel: {self.dopamina}")
        elif exito:
            self.registro.escribe("dispensador", "éxito a la primera. "
                                  "Sin sorpresa, sin dopamina: solo se graba "
                                  "lo que supera la predicción.")
        else:
            self.registro.escribe("dispensador", "fallo registrado. "
                                  "El fallo no se castiga: se archiva con su porqué.")
