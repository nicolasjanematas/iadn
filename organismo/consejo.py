"""EL CONSEJO — las voces internas que deliberan lo nuevo.

v0.1 lleva tres voces (el consejo completo tendrá siete):
  - Perceptor:    convierte el mundo en palabras.
  - Planificador: escribe la habilidad (código Python).
  - Pepito Grillo: el guardián. Su veto es MECÁNICO (harness), no una opinión.

Modo real: habla con un modelo local vía Ollama.
Modo mock (--mock): respuestas predefinidas para probar el bucle
completo sin modelo — la demo falla a propósito la primera vez
y aprende la segunda, para ver el ciclo entero.
"""

import re

import config

MOCK = False  # main.py lo activa con --mock


# ---------------------------------------------------------------------------
# Cliente Ollama
# ---------------------------------------------------------------------------
def ollama_disponible():
    try:
        import requests
        r = requests.get(config.OLLAMA_TAGS, timeout=3)
        return r.status_code == 200
    except Exception:
        return False


def _llamar_modelo(prompt: str, modelo: str = None) -> str:
    import requests
    r = requests.post(config.OLLAMA_URL, json={
        "model": modelo or config.MODELO,
        "prompt": prompt,
        "stream": False,
        "think": False,
        "options": {"temperature": 0.3, "num_predict": 2000},
    }, timeout=900)
    r.raise_for_status()
    return r.json()["response"]


def extraer_codigo(respuesta: str) -> str:
    m = re.search(r"```(?:python)?\s*\n(.*?)```", respuesta, re.DOTALL)
    if m:
        return m.group(1).strip()
    if "def politica(" in respuesta:
        return respuesta[respuesta.index("def politica("):].strip()
    raise ValueError("el planificador no devolvió un bloque de código")


# ---------------------------------------------------------------------------
# VOZ 1 — PERCEPTOR
# ---------------------------------------------------------------------------
def perceptor_describe(mundo) -> str:
    obs = mundo.observacion()
    if MOCK:
        return (f"Mundo {obs['tamano'][0]}x{obs['tamano'][1]}. "
                f"Estoy en {obs['posicion']}, la meta está en {obs['meta']}. "
                f"Veo {len(obs['trampas'])} trampas: {obs['trampas']}.")
    return _llamar_modelo(
        "Eres el Perceptor de un agente en un mundo de rejilla. Describe la "
        "situación en 3 frases: posición, meta, dónde están las trampas y "
        "qué implican. Datos (fila, columna):\n"
        f"{obs}\nDescripción:")


# ---------------------------------------------------------------------------
# VOZ 2 — PLANIFICADOR (escribe la habilidad)
# ---------------------------------------------------------------------------
_PROMPT_PLANIFICADOR = """\
Eres el Planificador de un agente en un mundo de rejilla. Escribe una
habilidad en Python: una función `politica(obs)` que devuelve la próxima
acción: "N", "S", "E" u "O".

obs es un diccionario:
- "posicion": (fila, columna) actual
- "meta": (fila, columna) objetivo
- "muros": lista de celdas infranqueables
- "trampas": lista de celdas MORTALES (jamás entrar)
- "tamano": (alto, ancho) del mundo

Reglas duras:
- Imports: SOLO puedes usar `from collections import deque` y `import math`.
  Cualquier otro import será vetado por el guardián. `deque` además viene
  ya disponible sin importar nada.
- Nada de while True, nada de os/sys/open/eval/exec.
- La función debe decidir UNA acción por llamada, rápido.
- Evita trampas SIEMPRE; evita muros; acércate a la meta.
- Una búsqueda en anchura (BFS) desde posicion hasta meta evitando
  muros y trampas es una buena estrategia.

Situación percibida:
{descripcion}

Fallos anteriores de este agente (aprende de ellos, no los repitas):
{fallos}

Responde SOLO con un bloque ```python ...``` que defina politica(obs)."""

# Políticas mock para probar el bucle sin modelo
_MOCK_GREEDY = '''\
def politica(obs):
    f, c = obs["posicion"]
    gf, gc = obs["meta"]
    if gc > c: return "E"
    if gc < c: return "O"
    if gf > f: return "S"
    if gf < f: return "N"
    return "N"
'''

_MOCK_BFS = '''\
def politica(obs):
    pos = tuple(obs["posicion"])
    meta = tuple(obs["meta"])
    prohibidas = {tuple(p) for p in obs["muros"]}
    prohibidas = prohibidas | {tuple(p) for p in obs["trampas"]}
    alto, ancho = obs["tamano"]
    if pos == meta:
        return "N"
    movs = [("N", (-1, 0)), ("S", (1, 0)), ("E", (0, 1)), ("O", (0, -1))]
    frente = deque([(pos, None)])
    vistos = {pos}
    while frente:
        actual, primera = frente.popleft()
        if actual == meta:
            if primera is not None:
                return primera
            return "N"
        for accion, (df, dc) in movs:
            sig = (actual[0] + df, actual[1] + dc)
            if 0 <= sig[0] < alto and 0 <= sig[1] < ancho:
                if sig not in prohibidas and sig not in vistos:
                    vistos.add(sig)
                    if primera is None:
                        frente.append((sig, accion))
                    else:
                        frente.append((sig, primera))
    return "N"
'''


_PISTA_PROFESOR = """
PISTA DEL PROFESOR (llevas varios fallos seguidos — sube el nivel de ayuda):
La estrategia ganadora es una búsqueda en anchura (BFS) sobre la rejilla:
1. frente = deque([(tuple(obs["posicion"]), None)]); visitadas = {posicion}
2. Mientras frente: saca (actual, primera). Si actual == meta: devuelve primera.
3. Para cada acción ("N","S","E","O"): calcula la celda siguiente; si está
   dentro del mundo, NO está en obs["muros"] ni en obs["trampas"] y no está
   visitada: márcala visitada y añade (siguiente, primera o accion).
4. Si se agota la frente, devuelve "N".
Implementa EXACTAMENTE esa estrategia. Nada de ir recto a la meta.
"""

def planificador_propone(descripcion: str, fallos: list) -> str:
    if MOCK:
        # Primera vez: política ingenua (irá recto a la trampa).
        # Tras fallos: política BFS que evita trampas y muros.
        return _MOCK_BFS if fallos else _MOCK_GREEDY
    fallos_txt = "\n".join(
        f"- {f['resumen']} → {f['resultado']}: {f.get('detalle', '')}"
        for f in fallos) or "(ninguno: es la primera vez)"
    prompt = _PROMPT_PLANIFICADOR.format(
        descripcion=descripcion, fallos=fallos_txt)
    if len(fallos) >= 2:
        prompt += _PISTA_PROFESOR
    respuesta = _llamar_modelo(prompt, modelo=config.MODELO_CODIFICADOR)
    return extraer_codigo(respuesta)


# ---------------------------------------------------------------------------
# REFLEXIÓN — el organismo mira su propio fallo (v0.1: una voz; en el
# sueño de v0.2 será el Lector Ajeno, adversario y sin contexto).
# ---------------------------------------------------------------------------
def reflexionar(resultado: str, detalle: str) -> str:
    if MOCK:
        if resultado == "reflejo":
            return ("Mi política iba recta a la meta sin mirar: intentó pisar "
                    "una trampa conocida y el reflejo espinal me detuvo. "
                    "Debo planificar la ruta completa evitando trampas y "
                    "muros, no solo acercarme a la meta.")
        return (f"Fallé ({resultado}): {detalle}. Necesito una política que "
                "razone sobre el mapa completo, no un impulso greedy.")
    return _llamar_modelo(
        "Eres un agente que acaba de fallar en un mundo de rejilla. "
        f"Resultado: {resultado}. Detalle: {detalle}. "
        "Explica en 2 frases qué hizo mal tu política anterior y qué debe "
        "hacer la siguiente para no repetirlo. Sé específico y honesto:")
