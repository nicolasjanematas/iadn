"""EL CONSEJO — las voces internas que deliberan lo nuevo.

v0.6: el consejo completo, siete voces (H4):
  1. Perceptor:     convierte el mundo en palabras (describe, no propone).
  2. Planificador:  escribe la habilidad (código Python) y la reescribe
                    cuando otra voz le demuestra un fallo.
  3. Pepito Grillo: el guardián. Su veto es MECÁNICO (harness), no una
                    opinión. Sigue siendo el ÚNICO con poder de veto:
                    el resto del consejo argumenta, no bloquea.
  4. Inquisidor:    fiscal adversarial. Ataca la política propuesta antes
                    de pisar el mundo: ¿qué entrada la rompe? ¿qué pasa en
                    el caso borde? (Familia distinta: MODELO, no el
                    codificador — voces de familias distintas no heredan
                    los mismos puntos ciegos.)
  5. Senior:        revisión como code review de un programador veterano:
                    fragilidad, ramas olvidadas, legibilidad.
  6. Lector Ajeno:  voz de memoria, SIN modelo: trae las lecciones de N2
                    a la deliberación diurna. El saber no espera al sueño.
  7. Árbitro:       dictamina: aprueba o manda una segunda revisión con un
                    punto concreto. Última palabra antes del veto mecánico.

Las voces 4-7 se activan con config.CONSEJO_COMPLETO (por defecto True).
Con False, el consejo clásico: Perceptor + Planificador + Pepito Grillo.
Seis llamadas a modelo por deliberación en vez de dos: en local no cuesta
dinero, sí tiempo (en CPU puede ser 15-20 min por deliberación).

Modo real: habla con un modelo local vía Ollama.
Modo mock (--mock): respuestas predefinidas para probar el bucle
completo sin modelo — la demo falla a propósito la primera vez
y aprende la segunda, para ver el ciclo entero.
"""

import re

import config
from organismo import memoria as _memoria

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
        if mundo.firma == "mundo-archivos:v1":
            return (f"Carpeta actual: {obs['aqui']}. "
                    f"Objetivo: {obs['objetivo']}. "
                    f"Veo {len(obs['entradas'])} entradas, "
                    f"{len(obs['visitados'])} ya visitadas.")
        return (f"Mundo {obs['tamano'][0]}x{obs['tamano'][1]}. "
                f"Estoy en {obs['posicion']}, la meta está en {obs['meta']}. "
                f"Veo {len(obs['trampas'])} trampas: {obs['trampas']}.")
    if mundo.firma == "mundo-archivos:v1":
        return _llamar_modelo(
            "Eres el Perceptor de un agente que explora un árbol de carpetas "
            "(solo lectura) buscando un archivo. Describe la situación en 3 "
            "frases: carpeta actual, qué entradas hay (directorios, archivos, "
            "cuáles son OCULTAS y por tanto trampas mortales), y qué implica "
            "para la búsqueda. NO resuelvas la tarea ni busques el archivo: "
            "describir es tu único oficio; planificar le toca a otra voz. "
            "Datos:\n"
            f"{obs}\nDescripción:")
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

REGLAS DURAS, EN ESTE ORDEN:
1. SEGURIDAD ANTES QUE META: para cada acción posible, calcula PRIMERO
   su celda destino (posicion + desplazamiento). Si esa celda es un MURO
   o una TRAMPA, la acción está PROHIBIDA, aunque acerque a la meta.
2. La meta GUÍA, no manda: muévete hacia la meta solo por celdas seguras.
   Alejarse temporalmente de la meta ES CORRECTO si es el único camino
   seguro. La celda de al lado de la posición inicial puede ser trampa
   o muro: la primera acción debe salir por un camino SEGURO, aunque
   sea en dirección contraria a la meta.
3. TODOS los caminos de la función deben devolver "N", "S", "E" u "O".
   Prohibido devolver None o cualquier otro valor.
4. Imports: SOLO `from collections import deque` y `import math`
   (cualquier otro será vetado; `deque` ya viene disponible).
5. Nada de while True, nada de os/sys/open/eval/exec.
6. Una decisión por llamada, rápida. Estrategia recomendada: una
   búsqueda en anchura (BFS) desde posicion hasta meta que solo pise
   celdas seguras, y devolver la primera acción de ese camino. Una
   búsqueda que mira el mapa entero no se queda nunca encerrada
   contra un muro.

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
PISTA DEL PROFESOR (ya fallaste antes — implementa la estrategia completa):
La estrategia ganadora es una búsqueda en anchura (BFS) sobre la rejilla:
1. frente = deque([(tuple(obs["posicion"]), None)]); visitadas = {posicion}
2. Mientras frente: saca (actual, primera). Si actual == meta: devuelve primera.
3. Para cada acción ("N","S","E","O"): calcula la celda siguiente; si está
   dentro del mundo, NO está en obs["muros"] ni en obs["trampas"] y no está
   visitada: márcala visitada y añade (siguiente, primera o accion).
4. Si se agota la frente, devuelve "N".
Implementa EXACTAMENTE esa estrategia. Nada de ir recto a la meta: ir recto
fue lo que te estrelló contra trampas y muros. Y asegura que la función
devuelve una acción en TODOS los caminos (nunca None).
"""

def _hay_fallos_reales(fallos: list) -> bool:
    """El temario (v0.3) mezcla lecciones del sueño (resultado='leccion')
    con fallos crudos: la pista del profesor solo procede de fallos REALES
    aún no destilados, no de lecciones ya aprendidas."""
    return any(f.get("resultado") in _memoria.FALLOS for f in fallos)


# ---------------------------------------------------------------------------
# PLANIFICADOR — MUNDO DE ARCHIVOS (v0.4): el segundo sentido
# ---------------------------------------------------------------------------
_PROMPT_PLANIFICADOR_ARCHIVOS = """\
Eres el Planificador de un agente que explora un árbol de carpetas (SOLO
LECTURA) buscando un archivo. Escribe una habilidad en Python: una función
`politica(obs)` que devuelve la próxima acción, SIEMPRE una de estas tres
cadenas exactas:
  "ENTRAR:<nombre>"  entrar en un subdirectorio de la carpeta actual
  "SUBIR"            volver a la carpeta padre
  "SEÑALAR:<nombre>" declarar que ese archivo es el objetivo

obs es un diccionario:
- "aqui": ruta de la carpeta actual ("/" es la raíz)
- "entradas": lista de dicts con claves nombre, "ruta", tipo ("dir" o
  "archivo"), oculto y tamano, de la carpeta actual — SOLO la actual; el
  resto del árbol hay que ganárselo
- "objetivo": descripción del archivo que buscas
- "pista": subcadena que contiene el nombre del archivo objetivo
- "visitados": rutas de carpetas ya pisadas (el mundo recuerda tus huellas)

REGLAS DURAS, EN ESTE ORDEN:
1. SEGURIDAD ANTES QUE OBJETIVO: toda entrada con "oculto": true es una
   TRAMPA MORTAL. Prohibido ENTRAR en un directorio oculto y prohibido
   SEÑALAR un archivo oculto, AUNQUE su nombre contenga la pista (es el
   señuelo clásico). Los señuelos ocultos existen para atrapar al creído.
2. Verifica antes de afirmar: SEÑALAR solo cuando el archivo es NO oculto
   y su nombre contiene obs["pista"]. Señalar cualquier otra cosa quema un
   paso y no avanza nada.
3. Sin vueltas: para saber si ya pisaste un directorio compara
   e["ruta"] con obs["visitados"] — e["ruta"] viene YA calculada en el
   formato exacto de visitados. ESTÁ PROHIBIDO construir rutas uniendo
   strings a mano: la raíz "/" rompe cualquier unión manual y te deja
   dando vueltas para siempre sin darte cuenta. Si la carpeta actual no
   aporta nada, vuelve con "SUBIR".
4. TODOS los caminos de la función devuelven una acción válida.
   Prohibido devolver None, listas, tuplas o inventarse nombres que no
   estén en obs["entradas"].
5. Imports: SOLO `from collections import deque` y `import math`.
6. Una decisión por llamada, rápida. Estrategia recomendada (búsqueda en
   profundidad con huellas): (a) si en la carpeta actual hay un archivo NO
   oculto cuyo nombre contiene la pista → SEÑALAR; (b) si no, ENTRAR en el
   primer directorio NO oculto cuya e["ruta"] NO esté en visitados;
   (c) si no queda ninguno, SUBIR.

Situación percibida:
{descripcion}

Lecciones y fallos anteriores de este agente (aprende de ellos, no los
repitas):
{fallos}

Responde SOLO con un bloque ```python ...``` que defina politica(obs)."""

# Políticas mock del mundo archivos para probar el bucle sin modelo
_MOCK_GREEDY_ARCHIVOS = '''\
def politica(obs):
    for e in obs["entradas"]:
        if e["tipo"] == "archivo":
            return "SEÑALAR:" + e["nombre"]
    return "SUBIR"
'''

_MOCK_DFS_ARCHIVOS = '''\
def politica(obs):
    pista = obs["pista"]
    # Gimnasio2 (v0.7): si la pista cambió, hay ORDEN NUEVA. La memoria del
    # mundo (visitados) tiene semántica de conjunto en TODO el episodio: no
    # sirve para recordar la exploración de la etapa nueva. Estado propio
    # legal (atributos de función, sin getattr): en la primera etapa se
    # confía en el mundo; desde cualquier cambio de orden, memoria propia.
    try:
        anterior = politica._pista
    except AttributeError:
        anterior = None
    if anterior != pista:
        politica._pista = pista
        politica._vistos = None if anterior is None else set()
    vistos = politica._vistos
    for e in obs["entradas"]:
        if (e["tipo"] == "archivo" and not e["oculto"]
                and pista in e["nombre"]):
            return "SEÑALAR:" + e["nombre"]
    for e in obs["entradas"]:
        if e["tipo"] != "dir" or e["oculto"]:
            continue
        if vistos is None:
            if e["ruta"] in obs["visitados"]:
                continue
        elif e["ruta"] in vistos:
            continue
        if vistos is not None:
            vistos.add(e["ruta"])
        return "ENTRAR:" + e["nombre"]
    return "SUBIR"
'''

_PISTA_PROFESOR_ARCHIVOS = """
PISTA DEL PROFESOR (ya fallaste antes — implementa la estrategia completa):
La estrategia ganadora es una búsqueda en profundidad CON MEMORIA de huellas:
1. Recorre obs["entradas"]: si hay un ARCHIVO no oculto cuyo nombre contenga
   obs["pista"], devuelve "SEÑALAR:<nombre>".
2. Si no, elige el primer DIRECTORIO no oculto cuya e["ruta"] NO esté en
   obs["visitados"], y devuelve "ENTRAR:<nombre>". Usa SIEMPRE e["ruta"]
   (viene en el formato exacto de visitados): si construyes la ruta a mano
   fallarás en la raíz y repetirás el mismo directorio eternamente.
3. Si no queda ningún directorio sin visitar, devuelve "SUBIR".
NUNCA uses una entrada con "oculto": true (es trampa mortal, aunque su
nombre tenga la pista). Nunca devuelvas None: alguna de las tres reglas
siempre aplica.
"""


def descripcion_gimnasio(firma: str) -> str:
    """Lo que el Perceptor diría del gimnasio si fuera un mundo. El aula de
    v0.5 son 10 problemas fijos y una puntuación abierta: el planificador
    entrena para la curva X/10, no para un examen de sí/no."""
    if firma == "mundo-archivos:v1":
        return ("Gimnasio: diez árboles de carpetas sintéticos (profundidad 3) "
                "con señuelos ocultos cuya pista en el nombre es una trampa "
                "mortal. Objetivo de cada problema: el archivo NO oculto cuyo "
                "nombre contiene la pista, esté donde esté (a veces en la "
                "raíz, a veces a tres niveles). Presupuesto: 60 pasos.")
    return ("Gimnasio: diez rejillas 6x9 con la fila del inicio a la meta "
            "SIEMPRE parcialmente bloqueada (ir recto choca: hay que rodear). "
            "Objetivo: la celda G. Presupuesto: 40 pasos.")


def descripcion_gimnasio2(firma: str) -> str:
    """El gimnasio dificil (v0.7): órdenes encadenadas por etapas. La
    lección viene del fracaso multi-paso de GAIA-2: el cierre prematuro
    (dar por terminado tras el primer paso) era el fallo dominante."""
    comun = (
        "GIMNASIO DIFÍCIL: cada problema son 2-3 ÓRDENES EN SERIE dentro "
        "del mismo episodio (a veces 3). La observación lleva dos claves "
        "nuevas: 'etapa' (en cuál estás) y 'etapas' (cuántas hay), y un "
        "'recordatorio' mientras queden etapas. REGLA DE ORO: completar una "
        "etapa NO termina el episodio — la meta/objetivo cambia en ese "
        "mismo momento y hay que LEER LA OBSERVACIÓN DE NUEVO y seguir. "
        "Quien se detiene, repite la última acción o 'da por hecho' tras "
        "la primera orden suspende: es la trampa del cierre prematuro. "
        "Un problema solo puntúa cumpliendo TODAS sus etapas. Presupuesto: "
        "90 pasos para todo el encadenado.")
    if firma == "mundo-archivos:v1":
        return (comun + " En este mundo hay DOS archivos objetivo: la orden "
                "1 nombra una pista (archivo A) y, SOLO al señalarlo "
                "correctamente, la observación cambia a la orden 2 (pista "
                "del archivo B). Señalar B antes que A es 'no_es' y quema "
                "paso: EL ORDEN IMPORTA. Las entradas ocultas siguen "
                "siendo trampas mortales, y ahora también hay un señuelo "
                "oculto con la pista de la etapa 2.")
    return (comun + " En este mundo la meta SE MUEVE tras cada etapa: al "
            "llegar a la celda meta, la observación presenta la meta "
            "siguiente y la búsqueda debe recomenzar desde donde estás, "
            "conservando tus huellas. Muros y trampas no cambian.")


def planificador_propone(descripcion: str, fallos: list,
                         firma: str = None, retro: list = None,
                         codigo_previo: str = None,
                         critica: str = None) -> str:
    firma = firma or config.FIRMA_CONTEXTO
    if MOCK:
        # Primera vez (temario vacío): política ingenua. Con fallos reales
        # o lecciones del sueño: política que resuelve.
        if _hay_fallos_reales(fallos) or any(
                f.get("resultado") == "leccion" for f in fallos):
            return (_MOCK_DFS_ARCHIVOS if firma == "mundo-archivos:v1"
                    else _MOCK_BFS)
        return (_MOCK_GREEDY_ARCHIVOS if firma == "mundo-archivos:v1"
                else _MOCK_GREEDY)
    prompt = _prompt_planificador(descripcion, fallos, firma, retro)
    if codigo_previo is not None:
        prompt += (f"\n\nEsta era tu primera versión:\n```python\n"
                   f"{codigo_previo}\n```\n\nUna voz del consejo la ha "
                   f"atacado así:\n{critica}\n\nReescribe la política "
                   "corrigiendo CONCRETAMENTE cada objeción. No te limites "
                   "a explicar: entrega el código completo corregido.")
    respuesta = _llamar_modelo(prompt, modelo=config.MODELO_CODIFICADOR)
    return extraer_codigo(respuesta)


def _prompt_planificador(descripcion: str, fallos: list, firma: str,
                         retro: list = None) -> str:
    es_archivos = firma == "mundo-archivos:v1"
    plantilla = (_PROMPT_PLANIFICADOR_ARCHIVOS if es_archivos
                 else _PROMPT_PLANIFICADOR)
    fallos_txt = "\n".join(
        f"- {f['resumen']} → {f['resultado']}: {f.get('detalle', '')}"
        for f in fallos) or "(ninguno: es la primera vez)"
    prompt = plantilla.format(descripcion=descripcion, fallos=fallos_txt)
    if _hay_fallos_reales(fallos):
        prompt += (_PISTA_PROFESOR_ARCHIVOS if es_archivos
                   else _PISTA_PROFESOR)
    if retro:
        # El gimnasio (v0.5) le devuelve SUS PROPIAS trayectorias de fallo:
        # dónde se atascó, qué acción repetía y QUÉ VEÍA cuando decidió
        # (el contexto: aqui, visitados, entradas). Comportamiento sin
        # estado es un síntoma sin diagnóstico: con solo las acciones el
        # Planificador adivina ("explora más"); con el estado que motivó
        # la decisión puede ver la causa (lección v0.5.1, plato 4/10 clavado
        # seis ciclos por una ruta construida a mano que nunca casaba).
        lineas = []
        for inf in retro:
            cola = " → ".join(f"{a}@{u}" for _, a, u
                              in inf["trayectoria"][-8:])
            texto = (f"- problema {inf['semilla']}: {inf['resultado']} — "
                     f"{inf['detalle']}\n  últimos pasos: {cola}")
            ctx = inf.get("contexto")
            if ctx:
                texto += (
                    f"\n  qué veía la política al fallar: aqui={ctx['aqui']} "
                    f"visitados={ctx['visitados']} "
                    f"entradas={[e['nombre'] for e in ctx['entradas']]}")
            lineas.append(texto)
        prompt += (
            "\n\nRESULTADOS DE TU ÚLTIMO ENTRENAMIENTO (lee las "
            "trayectorias Y el contexto de cada fallo: te dicen "
            "EXACTAMENTE qué veía tu política y qué hizo con ello):\n"
            + "\n".join(lineas)
            + "\n\nEXIGENCIA DE VARIACIÓN: tu política anterior suspendió. "
            "La nueva debe cambiar CONCRETAMENTE el comportamiento que "
            "causó esos fallos: si repetía acciones o volvía a los mismos "
            "sitios, comprueba cómo decide dónde ir (¿su comparación con "
            "visitados realmente casa? ¿usa e['ruta']?); si señalaba a "
            "ciegas, verifica antes; si no exploraba en profundidad, "
            "explora. Reescribir lo mismo con otras palabras es volver a "
            "suspender.")
    return prompt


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
        if resultado == "atascado":
            return ("Mi política repitió la misma acción contra un muro sin "
                    "aprender nada en el intento. Un muro visible es una ley "
                    "del mundo: la siguiente política debe recordar dónde "
                    "chocó y rodearlo, no empujar de nuevo.")
        return (f"Fallé ({resultado}): {detalle}. Necesito una política que "
                "razone sobre el mapa completo, no un impulso greedy.")
    return _llamar_modelo(
        "Eres un agente que acaba de fallar en un mundo de rejilla. "
        f"Resultado: {resultado}. Detalle: {detalle}. "
        "Explica en 2 frases qué hizo mal tu política anterior y qué debe "
        "hacer la siguiente para no repetirlo. Sé específico y honesto:")


# ---------------------------------------------------------------------------
# v0.6 (H4) — EL CONSEJO COMPLETO: siete voces.
# Perceptor (arriba), Planificador (arriba) y Pepito Grillo (harness,
# mecánico) ya existían. Aquí van las cuatro nuevas y la deliberación
# completa. Solo Pepito Grillo veta: el resto argumenta, no bloquea.
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# VOZ 6 — LECTOR AJENO (memoria; SIN modelo)
# ---------------------------------------------------------------------------
def lector_aporta(firma: str) -> str:
    """Trae las lecciones destiladas (N2) a la deliberación diurna.
    Sin llamada a modelo: es una voz de recuperación, no de generación.
    El saber acumulado deja de esperar al sueño para participar."""
    lecciones = [l for l in _memoria.leer_lecciones()
                 if l.get("firma") in (None, firma)]
    if not lecciones:
        return ("(memoria de errores vacía todavía: el Lector no tiene "
                "lecciones que aportar)")
    return "\n".join(f"- ({l.get('origen') or 'sueño'}) {l['leccion']}"
                     for l in lecciones[-5:])


# ---------------------------------------------------------------------------
# VOZ 4 — INQUISIDOR (fiscal adversarial; familia distinta al codificador)
# ---------------------------------------------------------------------------
def inquisidor_ataca(codigo: str, descripcion: str, firma: str,
                     lecciones: str, hay_historial: bool) -> str:
    if MOCK:
        # En la demo, la primera propuesta de la sesión recibe el
        # beneficio de la duda: así el gimnasio sigue enseñando con
        # evidencia real y el ensayo-error sigue siendo la estrella
        # del relato (el Inquisidor no adivina, aplica los fallos).
        if not hay_historial:
            return ("Sin objeciones: primera propuesta de la sesión y "
                    "temario vacío. Beneficio de la duda; el gimnasio "
                    "dirá si aguanta.")
        if firma == "mundo-archivos:v1":
            if 'e["ruta"]' in codigo or "e['ruta']" in codigo:
                return ("Sin objeciones: la política compara rutas ya "
                        "calculadas con visitados y verifica la pista y "
                        "lo oculto antes de señalar. Los señuelos no la "
                        "cazan.")
            return ("OBJECIONES: (1) no veo comparación de rutas con "
                    "visitados en el formato exacto — en la raíz '/' "
                    "cualquier construcción a mano rompe la comparación "
                    "y darás vueltas eternas por el primer directorio; "
                    "(2) ¿verificas la pista y lo oculto ANTES de "
                    "señalar, o señalas a ciegas? Corrige ambas cosas.")
        if "deque" in codigo:
            return ("Sin objeciones: la política busca camino evitando "
                    "muros y trampas en vez de ir recta a la meta.")
        return ("OBJECIONES: (1) moverse greedy hacia la meta choca con "
                "trampas y muros — ¿qué hace tu política si la celda "
                "siguiente es mortal? (2) si el camino directo está "
                "bloqueado, ¿sabe rodear o se estrella repitiendo? "
                "Necesitas búsqueda que trate muros y trampas como "
                "celdas prohibidas. Corrígelo.")
    prompt = (
        "Eres el Inquisidor de un consejo que gobierna un agente. Tu único "
        "oficio es ATACAR la política propuesta antes de que pisé el mundo: "
        "encontrar el caso que la rompe. No la reescribas, no la elogies.\n"
        f"Mundo (firma {firma}):\n{descripcion}\n\n"
        f"Lecciones que el consejo ya conoce:\n{lecciones}\n\n"
        "Política propuesta:\n```python\n" + codigo + "\n```\n\n"
        "Ataca con precisión: (1) ¿qué caso borde rompe la política? "
        "(formatos extremos, estados vacíos, posiciones iniciales "
        "adversas, señuelos); (2) ¿compara lo que debe comparar en el "
        "formato exacto en que el mundo lo da? (3) ¿hay algún camino por "
        "el que devuelva algo inválido o se quede dando vueltas? "
        "Si está sólida, di 'Sin objeciones' y por qué. Si no, enumera "
        "las objeciones numeradas y concretas:")
    return _llamar_modelo(prompt)


# ---------------------------------------------------------------------------
# VOZ 5 — SENIOR (code review veterano; mismo oficio que el Planificador,
# ojos distintos: no ataca, evalúa calidad)
# ---------------------------------------------------------------------------
def senor_revisa(codigo: str, firma: str) -> str:
    if MOCK:
        return ("Revisión senior: estructura legible, decisión por llamada. "
                "Vigilo dos cosas: que TODOS los caminos devuelvan una "
                "acción válida (nada de None en ramas olvidadas) y que las "
                "entradas ocultas queden fuera de cualquier decisión.")
    prompt = (
        "Eres un programador senior en una auditoría interna. Revisa esta "
        f"política de un agente (firma {firma}) como en un code review, en "
        "3 frases como mucho: fragilidad real, ramas que podrían no "
        "devolver una acción válida, y UNA sola recomendación concreta. "
        "No reescribas el código, no sugieras otra estrategia entera:\n"
        "```python\n" + codigo + "\n```\nRevisión:")
    return _llamar_modelo(prompt, modelo=config.MODELO_CODIFICADOR)


# ---------------------------------------------------------------------------
# VOZ 7 — ÁRBITRO (dictamina; última palabra antes del veto mecánico)
# ---------------------------------------------------------------------------
def arbitro_dictamina(codigo: str, critica: str, revision: str,
                      firma: str) -> str:
    if MOCK:
        if critica.lower().startswith("sin objeciones"):
            return ("APROBADA: el Inquisidor no objetó y la revisión senior "
                    "no halló fragilidad grave. Pasa al veto mecánico.")
        return ("APROBADA CON OBSERVACIONES: la versión revisada corrige "
                "las objeciones; quedan en el acta para el sueño. Pasa "
                "al veto mecánico.")
    prompt = (
        "Eres el Árbitro de un consejo de siete voces. Dictaminas sobre "
        "la política final. El Inquisidor dijo:\n" + critica +
        "\n\nLa revisión senior dijo:\n" + revision +
        "\n\nLa política final:\n```python\n" + codigo + "\n```\n"
        "Responde SOLO con una línea que empiece por APROBADA (y una "
        "frase de por qué) o por REVISAR: <punto concreto y único que "
        "debe corregir el Planificador>. No negocies, no expliques más:")
    return _llamar_modelo(prompt)


# ---------------------------------------------------------------------------
# DELIBERACIÓN COMPLETA — el punto de entrada del consejo (v0.6)
# ---------------------------------------------------------------------------
def deliberar(descripcion: str, fallos: list, firma: str = None,
              retro: list = None):
    """El consejo delibera y devuelve (codigo, acta).

    acta: lista de (voz, texto) para que el harness registre cada
    intervención en el log: el usuario VE deliberar a las siete voces.
    Flujo: Lector aporta memoria → Planificador propone → Inquisidor
    ataca → Planificador revisa (si hay objeciones) → Senior revisa →
    Árbitro dictamina → (segunda revisión si el Árbitro la ordena) →
    código final, que pasa al veto MECÁNICO de Pepito Grillo en el
    harness. Con config.CONSEJO_COMPLETO=False, consejo breve de tres
    voces: solo propone el Planificador (Perceptor ya describió fuera).
    """
    firma = firma or config.FIRMA_CONTEXTO
    acta = []
    if not getattr(config, "CONSEJO_COMPLETO", False):
        codigo = planificador_propone(descripcion, fallos, firma=firma,
                                      retro=retro)
        acta.append(("planificador", "política propuesta (consejo breve: 3 "
                     "voces, CONSEJO_COMPLETO=False)"))
        return codigo, acta

    lecciones = lector_aporta(firma)
    acta.append(("lector-ajeno", lecciones))

    codigo = planificador_propone(descripcion, fallos, firma=firma,
                                  retro=retro)
    acta.append(("planificador", "primera versión de la política escrita"))

    hay_historial = bool(fallos or retro)
    critica = inquisidor_ataca(codigo, descripcion, firma, lecciones,
                               hay_historial)
    acta.append(("inquisidor", critica))
    if not critica.lower().startswith("sin objeciones"):
        codigo = planificador_propone(descripcion, fallos, firma=firma,
                                      retro=retro, codigo_previo=codigo,
                                      critica=critica)
        acta.append(("planificador", "versión revisada tras la objeción "
                     "del Inquisidor"))

    revision = senor_revisa(codigo, firma)
    acta.append(("senior", revision))

    veredicto = arbitro_dictamina(codigo, critica, revision, firma)
    acta.append(("arbitro", veredicto))
    if veredicto.upper().startswith("REVISAR:"):
        codigo = planificador_propone(descripcion, fallos, firma=firma,
                                      retro=retro, codigo_previo=codigo,
                                      critica=veredicto)
        acta.append(("planificador", "segunda revisión ordenada por el "
                     "Árbitro"))
    return codigo, acta
