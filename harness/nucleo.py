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
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import config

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

# Atributos de introspección prohibidos (auditoría v0.7.2): desde un
# generador, .gi_frame.f_back llega al frame del gimnasio y de ahí a sus
# builtins/globals: fuga de la jaula verificada (PoC escribía archivos
# fuera del sandbox con código que Pepito aprobaba). HONESTIDAD: una lista
# negra AST nunca es una jaula completa — la definitiva es la ejecución en
# proceso hijo aislado (hoja de ruta v0.9). Esto cierra el vector demostrado.
ATRIBUTOS_PROHIBIDOS = {
    "gi_frame", "gi_code", "gi_running", "cr_frame", "cr_code",
    "ag_frame", "ag_code", "tb_frame", "tb_next",
    "f_back", "f_globals", "f_locals", "f_builtins", "f_code", "f_trace",
}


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
        # Imports: solo la lista blanca; el resto, veto.
        # v0.9.4 — parche de la auditoría externa: `import collections` a
        # secas dejaba pasar el MÓDULO ENTERO aunque la lista blanca solo
        # permitiera deque; collections expone `sys` importado internamente
        # como `_sys`, y de ahí sys.modules['os'] = fuga de la jaula
        # verificada (PoC escribió variables de entorno con código que
        # Pepito aprobaba). Regla nueva: un módulo con lista de nombres
        # cerrada SOLO entra vía `from X import nombre`.
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                permitido = IMPORTS_PERMITIDOS.get(alias.name)
                if permitido is None:
                    motivos.append(f"import prohibido: {alias.name} (línea roja 2)")
                elif permitido != "*":
                    motivos.append(
                        f"import prohibido: {alias.name} a secas — usa "
                        f"'from {alias.name} import ...' con: "
                        f"{', '.join(sorted(permitido))} (línea roja 2)")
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
        # Sin atributos con guion bajo, dunder incluido (__class__, _sys...).
        # El dunder ya estaba vetado desde v0.7; la auditoría externa
        # demostró que el simple guion bajo basta para la fuga: los módulos
        # de la stdlib importan sys/os internamente y los exponen como
        # atributos de un guion (collections._sys, os._os...). HONESTIDAD:
        # una lista negra AST nunca es una jaula completa — la definitiva
        # es la ejecución en proceso hijo aislado (hoja de ruta v0.9) —
        # pero el vector demostrado queda cerrado mecánicamente.
        if isinstance(nodo, ast.Attribute) and nodo.attr.startswith("_"):
            motivos.append(f"atributo prohibido: {nodo.attr}")
        # Sin introspección de frames (fuga de jaula verificada v0.7.2)
        if isinstance(nodo, ast.Attribute) and nodo.attr in ATRIBUTOS_PROHIBIDOS:
            motivos.append(f"atributo de introspección prohibido: {nodo.attr}")
        # Sin bucles potencialmente eternos
        if isinstance(nodo, ast.While) and isinstance(nodo.test, ast.Constant) \
                and nodo.test.value is True:
            motivos.append("while True prohibido (riesgo de bucle eterno)")
        # v0.9 — MEMORIA CLANDESTINA: el estado entre pasos vive SOLO en
        # el dict 'estado' que inyecta el harness (contrato de órganos) o
        # en obs, que el mundo enriquece. Guardarlo en atributos de la
        # propia función era "LEGAL pero prescindible": agujero de
        # honestidad del experimento de memoria. Ahora es veto mecánico.
        # Solo el ctx=Store importa: leer un atributo ajeno es Load y no
        # se toca (los falsos positivos se quedan fuera de la jaula).
        if isinstance(nodo, ast.Attribute) and isinstance(nodo.ctx, ast.Store):
            raiz = nodo.value
            while isinstance(raiz, ast.Attribute):
                raiz = raiz.value
            if isinstance(raiz, ast.Name) \
                    and raiz.id in ("politica", "percibir"):
                motivos.append(
                    f"memoria clandestina: {raiz.id}.{nodo.attr} — el "
                    "estado entre pasos vive en el dict 'estado' o en "
                    "obs, jamás en atributos de función (v0.9)")

    # Debe definir exactamente lo que el mundo espera
    if "def politica(" not in codigo:
        motivos.append("falta la función `politica(obs)` que el mundo invoca")
    # Contrato de órganos (v0.9): si el experimento está activo, el
    # artefacto aporta la PAREJA percibir+política en un solo archivo.
    if getattr(config, "ORGANOS", False) and "def percibir(" not in codigo:
        motivos.append("falta la función `percibir(obs, estado)` "
                       "(contrato de órganos v0.9)")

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
# WATCHDOG — presupuesto de ejecución para las habilidades (v0.2).
# Pepito Grillo revisa la FORMA del código (AST); el watchdog vigila la
# EJECUCIÓN: una habilidad con un bucle infinito que no sea `while True`
# literal pasaría el veto mecánico y congelaría al organismo para siempre
# (lección del primer cuelgue real: pasos=0, organismo muerto en su jaula).
# ---------------------------------------------------------------------------
LINEAS_MAX_POLITICA = 200_000   # instrucciones Python por decisión
SEGUNDOS_MAX_POLITICA = 5.0     # reloj de pared por decisión


class PresupuestoAgotado(Exception):
    """La habilidad consumió su presupuesto de CPU sin decidir una acción."""


def ejecutar_con_presupuesto(funcion, argumento,
                             max_lineas=LINEAS_MAX_POLITICA,
                             max_segundos=SEGUNDOS_MAX_POLITICA):
    """Ejecuta funcion(argumento) con un presupuesto de líneas y segundos.
    Si la habilidad se cuelga (bucle infinito, BFS mal escrito...), la
    interrumpe con PresupuestoAgotado en vez de congelar al organismo.
    Es la línea roja operativa: la forma se audita por AST, la ejecución
    por presupuesto. Ninguna habilidad puede secuestrar el latido."""
    estado = {"lineas": 0, "inicio": time.perf_counter()}

    def trazador(marco, evento, arg):
        if evento != "line":
            return trazador
        estado["lineas"] += 1
        if (estado["lineas"] > max_lineas
                or time.perf_counter() - estado["inicio"] > max_segundos):
            raise PresupuestoAgotado(
                f"presupuesto agotado ({estado['lineas']} líneas, "
                f"{time.perf_counter() - estado['inicio']:.1f}s): la política "
                "no llegó a decidir; sospecha de bucle infinito.")
        return trazador

    sys.settrace(trazador)
    try:
        return funcion(argumento)
    finally:
        sys.settrace(None)


# ---------------------------------------------------------------------------
# INTEGRIDAD — la batería de pruebas está CONGELADA.
# Si alguien (incluido el propio organismo) la modifica, el harness
# se niega a validar nada hasta que un humano selle de nuevo.
# ---------------------------------------------------------------------------
RUTA_SELLO = RUTA_HARNESS / "integridad.json"
# bateria.py (rejilla), bateria_archivos.py (v0.4) y gimnasio.py (v0.5):
# las tres congeladas. El sello se extiende, nunca se sustituye: un archivo
# nuevo se añade a la lista y se sella en cuanto se ve por primera vez;
# uno EXISTENTE con huella distinta sigue siendo violación de línea roja.
# v0.9: nucleo.py se congela también — la jaula se endurece ANTES de
# duplicar la superficie de ejecución con los órganos de percepción.
ARCHIVOS_CONGELADOS = ["bateria.py", "bateria_archivos.py", "gimnasio.py",
                       "gimnasio2.py", "gimnasio3.py", "gimnasio_deriva.py", "nucleo.py"]


def _sha256(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def verificar_integridad():
    huellas = {a: _sha256(RUTA_HARNESS / a) for a in ARCHIVOS_CONGELADOS}
    if not RUTA_SELLO.exists():
        RUTA_SELLO.write_text(json.dumps(huellas, indent=2))
        print("🔒 Integridad sellada por primera vez: baterías congeladas.")
        return True
    sello = json.loads(RUTA_SELLO.read_text())
    anadidos = [a for a in huellas if a not in sello]
    if anadidos:
        sello.update({a: huellas[a] for a in anadidos})
        RUTA_SELLO.write_text(json.dumps(sello, indent=2))
        print(f"🔒 Nuevo archivo congelado añadido al sello: "
              f"{', '.join(anadidos)}.")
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
