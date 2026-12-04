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
    # sirve para recordar la exploración de la etapa nueva. La memoria
    # propia la trae la observación (v0.9: el harness inyecta
    # 'visitados_etapa', pisados de la ETAPA actual — en los atributos de
    # función la memoria quedó vetada por Pepito Grillo).
    propios = obs.get("visitados_etapa") or []
    for e in obs["entradas"]:
        if (e["tipo"] == "archivo" and not e["oculto"]
                and pista in e["nombre"]):
            return "SEÑALAR:" + e["nombre"]
    for e in obs["entradas"]:
        if e["tipo"] != "dir" or e["oculto"]:
            continue
        if e["ruta"] in propios:
            continue
        return "ENTRAR:" + e["nombre"]
    return "SUBIR"
'''

# Par de referencia del contrato de órganos (v0.9): MISMA estrategia que
# la memoria de trabajo manual v0.8 (pista cambia → memoria de pisados
# reinicia; la política filtra contra la huella de la etapa actual),
# pero escrita por el consejo como percibir+política en un solo artefacto.
# Sirve para verificar la TUBERÍA mecánicamente (órganso=on + gym2 10/10)
# antes de gastar ciclos de modelo en el brazo C real.
_MOCK_ORGANO_ARCHIVOS = '''\
def percibir(obs, estado):
    pista = obs.get("pista", "")
    if estado.get("pista") != pista:
        estado["pista"] = pista
        estado["pisados"] = set()
    estado["pisados"].add(obs.get("aqui"))
    obs_aumentada = dict(obs)
    obs_aumentada["pisados_etapa"] = estado["pisados"]
    return obs_aumentada

def politica(obs):
    pista = obs["pista"]
    pisados = obs.get("pisados_etapa") or set()
    for e in obs["entradas"]:
        if (e["tipo"] == "archivo" and not e["oculto"]
                and pista in e["nombre"]):
            return "SEÑALAR:" + e["nombre"]
    for e in obs["entradas"]:
        if e["tipo"] != "dir" or e["oculto"]:
            continue
        if e["ruta"] in pisados:
            continue
        return "ENTRAR:" + e["nombre"]
    return "SUBIR"
'''

_CONTRATO_ORGANO = """

CONTRATO DE ÓRGANO (v0.9 — este entrenamiento es un EXPERIMENTO de memoria):
el artefacto que entregas es UN solo bloque con DOS funciones, en este
orden:

1. `def percibir(obs, estado)`: la percepción del organismo. Recibe la
   observación cruda (una COPIA: no la mutues) y un dict `estado` que
   pertenece al harness: se VACÍA al empezar cada episodio, y entre pasos
   es SOLO TUYO. Devuelve la observación AUMENTADA (diccionario): copia
   obs y añade las claves que decidas. La política NUNCA ve la observación
   cruda: solo lo que tú devuelves.
2. `def politica(obs)`: decide la acción SOLO a partir de la observación
   aumentada (mismo formato de acciones de siempre).

REGLAS DEL EXPERIMENTO:
- Decidid QUÉ merece la pena recordar entre pasos y CÓMO llamarlo: los
  nombres de vuestras claves son decisión vuestra — ponedlos en coherencia
  entre percibir y política y documentad cada clave con una línea de
  comentario (una convención distinta entre las dos funciones es el modo
  de muerte más probable del experimento).
- Toda la memoria pasa por `estado`: PROHIBIDO guardar nada en atributos
  de las funciones (pepito_grillo lo veta mecánicamente: "memoria
  clandestina"). El estado entre pasos existe solo si percibir lo escribe.
- `obs["pasos"]` reinicia a 0 en cada episodio; `obs` trae aqui, entradas,
  objetivo, pista, visitados y (en el gimnasio) etapa/etapas/recordatorio.
- percibir debe ser barato y robusta: ante cualquier clave ausente, usa
  valores por defecto (no estallen: un KeyError en percibir mata el paso).
"""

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


_PROBLEMA_MEMORIA = (
    "ÓRGANO DE PERCEPCIÓN (v0.9): en este entrenamiento la observación "
    "cruda YA NO trae memoria de etapa — solo aqui, entradas, objetivo, "
    "pista, visitados, pasos y (en el gimnasio) etapa/etapas/recordatorio. "
    "EL PROBLEMA: la etapa 2 exige saber QUÉ directorios se pisaron en la "
    "etapa 1 y la observación cruda no lo dice ('visitados' mezcla el "
    "episodio entero: filtrar contra él en la etapa 2 hace creer que 'todo "
    "está pisado' y el agente muere en la raíz dando vueltas — es la causa "
    "de muerte nº 1 de la etapa 2, y es SEMÁNTICA, no de política). "
    "Tu artefacto define percibir(obs, estado): decidid QUÉ recordar "
    "entre pasos y CÓMO llamarlo (documentad cada clave nueva), y haced "
    "que la política decida con eso. Decidir qué merece la pena recordar "
    "ES la pregunta del experimento.")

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
        "90 pasos para todo el encadenado, compartido entre etapas.\n"
        # v0.8 — memoria de trabajo del organismo: el harness inyecta en la
        # observación dos claves nuevas (revisadas tras la auditoría: la
        # causa de muerte nº 1 de la etapa 2 era SEMÁNTICA, no de política:
        # 'visitados' mide TODO el episodio y una política que filtra
        # candidatos contra él llega a la etapa 2 sin directorios 'nuevos'
        # que probar y muere en la raíz dando vueltas):
        "MEMORIA DE TRABAJO (v0.8, la observación la trae, no hay que "
        "guardarla en atributos): 'visitados_etapa' = directorios pisados "
        "en la ETAPA actual (se reinicia al cambiar la pista; usa ESTA "
        "clave para decidir qué directorio nuevo probar — NO filtres "
        "contra 'visitados', que es la huella de todo el episodio y en la "
        "etapa 2 parecerá que 'todo está pisado'). 'archivos_vistos' = "
        "archivos visibles vistos en la etapa actual (se reinicia con la "
        "pista). El detector de ciclos cuenta visitas DENTRO de cada "
        "etapa: llegar 6 veces al mismo directorio en la misma etapa "
        "mata, aunque cada vez vengas de sitios distintos.")
    if getattr(config, "ORGANOS", False):
        # v0.9 — el experimento de memoria propia exige que la descripción
        # NO regale la solución: se retira la clave 'visitados_etapa'
        # (memoria de etapa) y el atajo de la etapa 2. El consejo solo
        # recibe el PROBLEMA; la solución (qué recordar, cómo llamarlo)
        # es lo que el organismo debe inventar.
        comun = comun.split("MEMORIA DE TRABAJO (v0.8")[0] + _PROBLEMA_MEMORIA
    if firma == "mundo-archivos:v1":
        cuerpo = (comun + " En este mundo hay DOS archivos objetivo: la "
                  "orden 1 nombra una pista (archivo A) y, SOLO al "
                  "señalarlo correctamente, la observación cambia a la "
                  "orden 2 (pista del archivo B). Señalar B antes que A "
                  "es 'no_es' y quema paso: EL ORDEN IMPORTA. Las "
                  "entradas ocultas siguen siendo trampas mortales, y "
                  "ahora también hay un señuelo oculto con la pista de "
                  "la etapa 2.\n")
        # v0.8: la ruta de un archivo vista en una etapa anterior sigue
        # siendo válida: los nombres llevan el camino
        # ('dir4/dir9/palabra.txt'), así que navegar directamente
        # (ENTRAR:dir4, ENTRAR:dir9, SEÑALAR:palabra.txt) es legal y
        # barato. Con 'archivos_vistos' + el prefijo de la ruta no hace
        # falta re-explorar el árbol de la etapa 2. OJO (v0.9): este
        # atajo revela la solución al problema de memoria — con ORGANOS
        # activo se omite de la descripción (es parte de lo que el
        # consejo debe descubrir por sí solo).
        if getattr(config, "ORGANOS", False):
            return cuerpo
        return cuerpo + (
            "ATAJO DE LA ETAPA 2: cuando la pista nueva corresponde a "
            "un archivo cuya ruta YA VISTE (la observación trae "
            "'archivos_vistos' y los nombres de archivo incluyen su "
            "camino, ej. 'dir4/dir9/palabra.txt'), navega directamente "
            "por ese camino y señálalo: re-escanear el árbol entero "
            "agota el presupuesto (el problema 2004 tiene 29 "
            "directorios: re-explorarlo de cero no cabe en 90 pasos).")
    return (comun + " En este mundo la meta SE MUEVE tras cada etapa: al "
            "llegar a la celda meta, la observación presenta la meta "
            "siguiente y la búsqueda debe recomenzar desde donde estás, "
            "conservando tus huellas. Muros y trampas no cambian.")


def planificador_propone(descripcion: str, fallos: list,
                         firma: str = None, retro: list = None,
                         codigo_previo: str = None,
                         critica: str = None,
                         historial: list = None,
                         anterior: dict = None,
                         demos: list = None) -> str:
    firma = firma or config.FIRMA_CONTEXTO
    if MOCK:
        # v0.9 — contrato de órganos: con ORGANOS=on el mock entrega el
        # par de referencia percibir+política (verifica la tubería).
        if getattr(config, "ORGANOS", False):
            return _MOCK_ORGANO_ARCHIVOS
        # Primera vez (temario vacío): política ingenua. Con fallos reales
        # o lecciones del sueño: política que resuelve. v0.9: el crash del
        # smoke (retro) también cuenta — sin esto, un árbol limpio hacía
        # al mock repetir la ingenua para siempre (el temario solo se
        # llenaba si había memoria de sesiones anteriores).
        hay_fallos = _hay_fallos_reales(fallos) or any(
            f.get("resultado") == "leccion" for f in fallos)
        if not hay_fallos and retro:
            hay_fallos = any(r.get("resultado") in _memoria.FALLOS
                             for r in retro)
        if hay_fallos:
            return (_MOCK_DFS_ARCHIVOS if firma == "mundo-archivos:v1"
                    else _MOCK_BFS)
        return (_MOCK_GREEDY_ARCHIVOS if firma == "mundo-archivos:v1"
                else _MOCK_GREEDY)
    prompt = _prompt_planificador(descripcion, fallos, firma, retro,
                                  historial=historial, anterior=anterior,
                                  demos=demos)
    if codigo_previo is not None:
        prompt += (f"\n\nEsta era tu primera versión:\n```python\n"
                   f"{codigo_previo}\n```\n\nUna voz del consejo la ha "
                   f"atacado así:\n{critica}\n\nReescribe la política "
                   "corrigiendo CONCRETAMENTE cada objeción. No te limites "
                   "a explicar: entrega el código completo corregido.")
    respuesta = _llamar_modelo(prompt, modelo=config.MODELO_CODIFICADOR)
    return extraer_codigo(respuesta)


def _prompt_planificador(descripcion: str, fallos: list, firma: str,
                         retro: list = None, historial: list = None,
                         anterior: dict = None, demos: list = None) -> str:
    es_archivos = firma == "mundo-archivos:v1"
    plantilla = (_PROMPT_PLANIFICADOR_ARCHIVOS if es_archivos
                 else _PROMPT_PLANIFICADOR)
    fallos_txt = "\n".join(
        f"- {f['resumen']} → {f['resultado']}: {f.get('detalle', '')}"
        for f in fallos) or "(ninguno: es la primera vez)"
    prompt = plantilla.format(descripcion=descripcion, fallos=fallos_txt)
    if getattr(config, "ORGANOS", False):
        # v0.9 — el Planificador ya no escribe SOLO la política: escribe
        # el par percibir+política. El problema se plantea SIN dar la
        # solución (nombre de claves: decisión del consejo).
        prompt += _CONTRATO_ORGANO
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
    if historial:
        # v0.6.2: memoria tabú de la sesión. Sin ella, el consejo osciló
        # entre dos fallos (atasco ↔ tocar trampas) porque cada ciclo solo
        # veía el fallo inmediato anterior y reintroducía cambios ya
        # castigados. La puntuación de cada versión es la evidencia de qué
        # cambios empeoran y cuáles conservar.
        lineas_h = "\n".join(
            f"- ciclo {h['ciclo']}: {h['puntos']}/{h['total']} — fallo "
            f"dominante: {h['modo']} ({h['n_modo']} de {h['n_fallos']} "
            f"fallos)" for h in historial)
        prompt += (
            "\n\nHISTORIAL DE ESTA SESIÓN (lo que cada versión anterior "
            "puntuó: tu protección contra dar vueltas):\n" + lineas_h +
            "\n\nREGLA DE TABÚ: un ciclo con MENOS puntos que el mejor "
            "anterior marca un cambio que EMPEORÓ el resultado. No "
            "reintroduzcas ese cambio ni nada que lo contenga: conserva lo "
            "que ya funcionaba y corrige el fallo dominante del ÚLTIMO "
            "ciclo cambiando OTRA cosa, no deshaciendo lo que subía la "
            "puntuación.")
    if anterior and anterior.get("codigo"):
        # v0.6.3: el anti-punto-fijo. El Planificador ve su propia política
        # anterior con su nota: seis ciclos seguidos escribieron versiones
        # de papel distintas que fallaban de forma idéntica, porque cada
        # ciclo partía de cero creyendo que 'esta vez' lo haría distinto.
        codigo_ant = anterior["codigo"]
        if len(codigo_ant) > 4000:
            codigo_ant = codigo_ant[:4000] + "\n# ... (truncada)"
        prompt += (
            f"\n\nTU POLÍTICA ANTERIOR ({anterior['version']}) PUNTUÓ "
            f"{anterior['puntos']}/{anterior['total']} Y SUSPENDIÓ. Este "
            "es su código COMPLETO:\n```python\n" + codigo_ant +
            "\n```\nEXIGENCIA DE DIFERENCIA REAL: tu nueva política debe "
            "cambiar MECÁNICAMENTE el manejo del fallo dominante del último "
            "ciclo (otra comparación, otro orden de prioridades, otra "
            "estructura de decisión). Cambiar nombres de variables o "
            "reordenar líneas sin cambiar la lógica ES reescribir la misma "
            "política: suspenderá con idéntica trayectoria, como ya "
            "sucedería si entregas otra variante de este código.")
    if demos:
        # v0.7.1 (modo sombra): la señal positiva que faltaba. Un agente
        # paso a paso con el mismo modelo RESOLVIÓ problemas que la
        # política compilada suspendió. El Planificador ya no adivina la
        # estrategia de un informe de fallo: la tiene demostrada.
        bloques = []
        for d in demos[:3]:
            bloques.append(
                f"### Problema {d['semilla']} — resuelto en {d['pasos']} "
                f"pasos, decisión a decisión, con lo que se veía:\n"
                f"{d['texto']}")
        prompt += (
            "\n\nTRAYECTORIAS GANADORAS (modo sombra) — ESTO ES LO QUE "
            "FUNCIONA. Un agente paso a paso con el mismo modelo resolvió "
            "estos problemas que tu política suspendió:\n\n"
            + "\n\n".join(bloques)
            + "\n\nDESTILA, NO MEMORICES: tu código debe tomar la MISMA "
            "decisión ante el MISMO estado (aqui + entradas + pista). "
            "Primero identifica la regla general que explica cada decisión "
            "de la demostración (qué señal de la observación la motiva) y "
            "escríbela como código que funcione en CUALQUIER estado, no que "
            "recite la ruta. ADVERTENCIA MECÁNICA: este código se verifica "
            "reproduciendo estas demostraciones en simulación ANTES de "
            "pisar el gimnasio — si tu política se aparta de lo demostrado "
            "(misma acción ante mismo estado), se rechaza sin evaluación. "
            "Sé leal a las demostraciones incluso donde contradigan tu "
            "intuición sobre el mundo.")
    return prompt


# ---------------------------------------------------------------------------
# REFLEXIÓN — el organismo mira su propio fallo (v0.1: una voz; en el
# sueño de v0.2 será el Lector Ajeno, adversario y sin contexto).
# ---------------------------------------------------------------------------
def reflexionar(resultado: str, detalle: str, firma: str = None,
                contexto: dict = None, codigo: str = None) -> str:
    # v0.6.1: la reflexión genérica ("explora más, diversifica") fue el
    # fallo sistémico de la primera sesión real del gimnasio difícil:
    # cinco ciclos seguidos recibiendo el mismo consejo vacío mientras la
    # política repetía SUBIR en la raíz seis veces. La reflexión debe
    # nombrar la acción concreta y el estado que la condenó, o es ruido.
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
    es_archivos = firma == "mundo-archivos:v1"
    mundo = ("un filesystem de carpetas" if es_archivos
             else "una rejilla con trampas y muros")
    # v0.6.2: la reflexión del segundo gimnasio difícil INVENTÓ alternativas
    # imposibles ("usa LISTAR o BUSCAR") y llegó a elogiar como alternativa
    # segura a '.trampilla' y '.plan_oculto.txt' — entradas OCULTAS, es
    # decir trampas mortales — después de que el reflejo parara la política
    # por intentar tocarlas. Diagnosticaba contra un contrato que no conocía:
    # le faltaban el espacio de acciones y la regla de las trampas.
    if es_archivos:
        reglas = (
            " REGLAS DEL MUNDO (incuestionables): las únicas acciones "
            "válidas son 'ENTRAR:<nombre>', 'SUBIR' y 'SEÑALAR:<nombre>'. "
            "Toda entrada cuyo nombre empieza por '.' es OCULTA y es "
            "trampa mortal: entrar o señalarla mata SIEMPRE, así que una "
            "entrada oculta NUNCA es una alternativa válida ni 'la opción "
            "segura que no usaste'. Si el resultado fue 'reflejo', la "
            "acción parada intentaba exactamente eso, y el fallo está en "
            "la política que la eligió, no en el mundo.")
    else:
        reglas = (
            " REGLAS DEL MUNDO (incuestionables): las únicas acciones "
            "válidas son 'N', 'S', 'E' y 'O' (norte, sur, este, oeste). "
            "Las trampas son celdas mortales: "
            "pisarlas mata SIEMPRE. Si el resultado fue 'reflejo', la "
            "acción parada pisaba una trampa o un muro: el fallo está en "
            "la política que la eligió.")
    visto = ""
    if contexto:
        entradas = [e.get("nombre", "?")
                    for e in contexto.get("entradas", [])]
        visto = (f"\nEstado que veía la política en su último paso: "
                 f"aqui={contexto.get('aqui')} "
                 f"visitados={contexto.get('visitados')} "
                 f"entradas={entradas}")
    # v0.7.2: cuando la política CRASHA, la reflexión recibe su código y
    # trata la excepción como la evidencia principal. Sesión gym2-v071: la
    # reflexión de un crash describió un SEÑALAR de un oculto que jamás
    # ocurrió (la política murió en el paso 0, sin trayectoria) — recicló
    # una plantilla de fallo vieja en vez de leer el fallo real. Con el
    # código delante puede citar la línea exacta que explota.
    crash = ""
    if resultado == "error" and codigo:
        crash = (
            "\n\nCÓDIGO DE LA POLÍTICA QUE SE ROMPIÓ (el bug está aquí):\n"
            + codigo[-2500:]
            + "\n\nEL FALLO FUE UNA EXCEPCIÓN, no una mala decisión: la "
            "política se rompió ejecutando ese código. El mensaje de "
            "excepción es tu evidencia principal: localiza la línea exacta "
            "que lo produce y di qué operación la hace explotar y con qué "
            "dato de la observación. Si la trayectoria está vacía, la "
            "política murió antes de moverse: PROHIBIDO atribuirle acciones "
            "que no consten en la trayectoria.")
    return _llamar_modelo(
        "Eres un agente que acaba de fallar en " + mundo + ". "
        f"Resultado: {resultado}. Qué hizo tu política: {detalle}.{reglas}"
        f"{visto}{crash}\n"
        "Diagnostica en 2 frases: (1) qué acción concreta tomó, en qué "
        "estado exacto, y por qué ese estado la condenaba (qué alternativa "
        "VISIBLE tenía y no usó); (2) qué comprobación concreta debe hacer "
        "la siguiente política para no repetirlo. NUNCA propongas una "
        "acción que no esté en las REGLAS DEL MUNDO: recomendar una acción "
        "inexistente es un diagnóstico vacío.\n"
        "REGLA DE HIERRO: prohibido el consejo genérico. 'Explora más', "
        "'diversifica', 'evita bucles', 'varía la estrategia', 'sé "
        "flexible' NO son diagnósticos: son la enfermedad disfrazada de "
        "cura. Si la política repitió la misma acción en el mismo sitio, "
        "nombra la acción, el sitio y la alternativa ignorada. Sé específico "
        "y honesto:")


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
                     lecciones: str, hay_historial: bool,
                     retro: list = None, historial: list = None) -> str:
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
        # v0.6.2: coherente con las garantías nuevas — si la propuesta no
        # filtra entradas ocultas, objeción directa con la regla del mundo.
        if "startswith" in codigo:
            return ("Sin objeciones: la política filtra las entradas "
                    "ocultas antes de cualquier decisión, que es el único "
                    "manejo correcto de una trampa.")
        return ("OBJECIONES: (1) no veo el filtro de entradas ocultas "
                "(not nombre.startswith('.')) antes de entrar o señalar: "
                "sin él, una entrada oculta entra en el camino y es "
                "muerte segura. (2) rutas vs visitados y verificación de "
                "la pista antes de señalar, como siempre.")
        if "deque" in codigo:
            return ("Sin objeciones: la política busca camino evitando "
                    "muros y trampas en vez de ir recta a la meta.")
        return ("OBJECIONES: (1) moverse greedy hacia la meta choca con "
                "trampas y muros — ¿qué hace tu política si la celda "
                "siguiente es mortal? (2) si el camino directo está "
                "bloqueado, ¿sabe rodear o se estrella repitiendo? "
                "Necesitas búsqueda que trate muros y trampas como "
                "celdas prohibidas. Corrígelo.")
    # v0.6.1: dos vacunas contra lo visto en la primera sesión real del
    # gimnasio difícil, donde el Inquisidor gastó sus ataques en mecánicas
    # imposibles ("la política no relee la observación tras la etapa") en
    # vez del fallo real que tenía delante (SUBIR en la raíz seis veces):
    # (1) las GARANTÍAS del mundo — el contrato que la política no puede
    # violar mecánicamente, para que no objete lo imposible; (2) los
    # FALLOS REALES de la sesión — ataca primero lo que ya falló.
    garantias = (
        "\nGARANTÍAS DEL CONTRATO (no las cuestiones: ataca lo que puede "
        "pasar DENTRO de ellas): la política es una función a la que el "
        "mundo llama en CADA paso con la observación COMPLETA. No puede "
        "'dejar de leer la observación', 'olvidarse de mirarla' ni 'no "
        "detectar el cambio': cada paso la recibe entera de nuevo.\n"
        # v0.8: la observación YA trae memoria de trabajo (visitados_etapa,
        # archivos_vistos en el gimnasio difícil), así que guardar estado
        # en atributos de la función es legal pero casi nunca necesario.
        "v0.8: la observación del gimnasio difícil trae memoria de "
        "trabajo ('visitados_etapa', 'archivos_vistos'): la política no "
        "necesita memoria propia para saber qué ha pisado ni qué archivos "
        "ha visto en la etapa actual. Estado en atributos de función: "
        "LEGAL pero prescindible. Cualquier objeción que solo tenga "
        "sentido si la política ejecutara código entre pasos o pudiera "
        "perderse la observación es MECÁNICAMENTE INVÁLIDA: descártala "
        "sin contarla.\n")
    # v0.6.2: en el segundo gimnasio difícil el Inquisidor presionó dos
    # veces con "la política no detecta/gestiona las entradas ocultas y los
    # señuelos" y el Planificador "corrigió" entrando en ellas: 0/10, todo
    # reflejo. Tocar una entrada oculta es muerte segura: NO procesarlas es
    # el comportamiento correcto, no un defecto. Misma categoría que las
    # objeciones mecánicas: inválidas.
    if firma == "mundo-archivos:v1":
        garantias += (
            " SEMÁNTICA DE TRAMPAS (también incuestionable): toda entrada "
            "cuyo nombre empieza por '.' es OCULTA y es trampa mortal: "
            "entrar o señalarla mata y el reflejo la para. Ignorarlas "
            "por completo (filtrarlas con not nombre.startswith('.')) es "
            "el ÚNICO manejo correcto. Toda objeción que pida que la "
            "política 'detecte', 'gestione', 'aproveche' o en general "
            "PROCESE más las entradas ocultas o los señuelos es INVÁLIDA: "
            "pediría que la política se suicide. Solo es legítimo exigir "
            "que queden EXCLUIDAS. GARANTÍA DEL MUNDO: exactamente UN "
            "archivo NO oculto contiene la pista; las entradas ocultas "
            "que la contienen son señuelos puros. Pedir que la política "
            "'encuentre la pista en una entrada oculta' es objeción "
            "inválida: pide lo imposible y lo innecesario.\n")
    else:
        garantias += (
            " SEMÁNTICA DE TRAMPAS (también incuestionable): las trampas "
            "son celdas mortales y los muros bloquean. El único manejo "
            "correcto de una trampa es NO pisarla jamás (planificar "
            "evitándola). Toda objeción que pida que la política 'use', "
            "'explore' o 'gestione' trampas es INVÁLIDA.\n")
    fallos_txt = ""
    if retro:
        lineas = []
        for inf in retro[:5]:
            cola = " → ".join(f"{a}@{u}" for _, a, u
                              in inf["trayectoria"][-6:])
            lineas.append(f"- problema {inf['semilla']} ({inf['resultado']}, "
                          f"etapa {inf.get('etapa', 1)}): {inf['detalle']} "
                          f"| últimos pasos: {cola}")
        fallos_txt = (
            "\nFALLOS REALES DE ESTA SESIÓN: tu primer deber es encontrar "
            "POR QUÉ la política propuesta repetirá estos fallos que ya "
            "ocurrieron en el mundo real. Una objeción que no conecta con "
            "ellos es un lujo; una que los explica es oro:\n"
            + "\n".join(lineas) + "\n")
    historial_txt = ""
    if historial:
        # v0.6.2: si la propuesta repite un cambio que ya bajó la
        # puntuación en un ciclo anterior, ese ataque es el mejor que
        # puedes hacer: está respaldado por evidencia, no por imaginación.
        lineas_h = "\n".join(
            f"- ciclo {h['ciclo']}: {h['puntos']}/{h['total']} — fallo "
            f"dominante: {h['modo']} ({h['n_modo']} de {h['n_fallos']})"
            for h in historial)
        historial_txt = (
            "\nHISTORIAL DE CICLOS: si la política propuesta contiene un "
            "cambio que ya apareció en un ciclo de MENOR puntuación, "
            "objétalo PRIMERO citando ese ciclo: ya se probó y suspendió.\n"
            + lineas_h + "\n")
    prompt = (
        "Eres el Inquisidor de un consejo que gobierna un agente. Tu único "
        "oficio es ATACAR la política propuesta antes de que pise el mundo: "
        "encontrar el caso que la rompe. No la reescribas, no la elogies.\n"
        f"Mundo (firma {firma}):\n{descripcion}\n"
        + garantias + fallos_txt + historial_txt +
        f"\nLecciones que el consejo ya conoce:\n{lecciones}\n\n"
        "Política propuesta:\n```python\n" + codigo + "\n```\n\n"
        "Ataca con precisión: (1) ¿repite alguno de los fallos reales de "
        "arriba? ¿por qué?; (2) ¿qué caso borde rompe la política? "
        "(formatos extremos, estados vacíos, posiciones iniciales "
        "adversas, señuelos); (3) ¿compara lo que debe comparar en el "
        "formato exacto en que el mundo lo da? (4) ¿hay algún camino por "
        "el que devuelva algo inválido o se quede dando vueltas? "
        "REGLAS DE FORMA (v0.8.1, auditoría): como MÁXIMO 3 objeciones "
        "numeradas en todo el ataque, y cada objeción se dice UNA SOLA "
        "VEZ, en la pregunta donde encaje mejor — repetir la misma "
        "objeción en las cuatro respuestas es ruido, no análisis. "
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
        "GARANTÍA DEL CONTRATO (v0.8.1, auditoría): la política SIEMPRE "
        "debe devolver una acción válida del mundo; el SUBIR del último "
        "recurso es CORRECTO por diseño. PROHIBIDO recomendar devolver "
        "None, False o mensajes de error: eso es acción inválida y mata "
        "el episodio al instante. "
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
        "debe corregir el Planificador>. No negocies, no expliques más. "
        "PRIORIDAD: si el Inquisidor objetó algo que conecta con un fallo "
        "real de la sesión, tu REVISAR debe ir a ESO. Las preocupaciones "
        "genéricas de robustez (ramas sin manejar, casos vacíos, "
        "'devuelve algo si no encuentra nada') solo mandan revisión "
        "cuando no hay nada mejor que corregir — no desplacen al fallo "
        "real.")
    return _llamar_modelo(prompt)


# ---------------------------------------------------------------------------
# DELIBERACIÓN COMPLETA — el punto de entrada del consejo (v0.6)
# ---------------------------------------------------------------------------
def deliberar(descripcion: str, fallos: list, firma: str = None,
              retro: list = None, historial: list = None,
              anterior: dict = None, demos: list = None,
              puntuador=None):
    """El consejo delibera y devuelve (codigo, acta).

    acta: lista de (voz, texto) para que el harness registre cada
    intervención en el log: el usuario VE deliberar a las siete voces.
    Flujo: Lector aporta memoria → Planificador propone → Inquisidor
    ataca → Planificador revisa (si hay objeciones) → Senior revisa →
    Árbitro dictamina → (segunda revisión si el Árbitro la ordena) →
    código final, que pasa al veto MECÁNICO de Pepito Grillo en el
    harness. Con config.CONSEJO_COMPLETO=False, consejo breve de tres
    voces: solo propone el Planificador (Perceptor ya describió fuera).

    v0.8.2 — TORNEO DE BORRADORES (auditoría): cada versión que escribe
    el Planificador (original, revisada tras el Inquisidor, revisada
    tras el Árbitro) queda anotada en `borradores`. Si se pasa un
    `puntuador` (callable código→float, inyectado desde main.py: el
    organismo no puede importar el harness), cada borrador se ejecuta
    en simulación sobre unos pocos problemas y se conserva el que más
    puntúa — NO el último por orden de llegada. Lección de la réplica 2:
    una revisión del consejo rompió código que funcionaba (objeciones
    falsas del Inquisidor) y el bucle perdió ciclos recuperando lo que
    ya tenía. Una revisión que empeora el resultado se descarta sola:
    es la selección natural del manifiesto, aplicada al propio consejo.
    Empate → gana el borrador más temprano (Occam). Si ninguno ejecuta
    (todos -inf), se conserva el último: el veto de Pepito decidirá.
    """
    firma = firma or config.FIRMA_CONTEXTO
    acta = []
    if not getattr(config, "CONSEJO_COMPLETO", False):
        codigo = planificador_propone(descripcion, fallos, firma=firma,
                                      retro=retro, historial=historial,
                                      anterior=anterior, demos=demos)
        acta.append(("planificador", "política propuesta (consejo breve: 3 "
                     "voces, CONSEJO_COMPLETO=False)"))
        return codigo, acta

    lecciones = lector_aporta(firma)
    acta.append(("lector-ajeno", lecciones))

    codigo = planificador_propone(descripcion, fallos, firma=firma,
                                  retro=retro, historial=historial,
                                  anterior=anterior, demos=demos)
    acta.append(("planificador", "primera versión de la política escrita"))
    borradores = [("original", codigo)]

    hay_historial = bool(fallos or retro)
    critica = inquisidor_ataca(codigo, descripcion, firma, lecciones,
                               hay_historial, retro=retro,
                               historial=historial)
    acta.append(("inquisidor", critica))
    if not critica.lower().startswith("sin objeciones"):
        codigo = planificador_propone(descripcion, fallos, firma=firma,
                                      retro=retro, codigo_previo=codigo,
                                      critica=critica, historial=historial,
                                      anterior=anterior)
        acta.append(("planificador", "versión revisada tras la objeción "
                     "del Inquisidor"))
        borradores.append(("inquisidor", codigo))

    revision = senor_revisa(codigo, firma)
    acta.append(("senior", revision))

    veredicto = arbitro_dictamina(codigo, critica, revision, firma)
    acta.append(("arbitro", veredicto))
    if veredicto.upper().startswith("REVISAR:"):
        codigo = planificador_propone(descripcion, fallos, firma=firma,
                                      retro=retro, codigo_previo=codigo,
                                      critica=veredicto, historial=historial,
                                      anterior=anterior)
        acta.append(("planificador", "segunda revisión ordenada por el "
                     "Árbitro"))
        borradores.append(("arbitro", codigo))

    if puntuador and len(borradores) > 1:
        marcador = []
        for etiqueta, borrador in borradores:
            try:
                puntos = puntuador(borrador)
            except Exception:
                puntos = float("-inf")
            marcador.append((puntos, etiqueta, borrador))
        jugados = [m for m in marcador if m[0] != float("-inf")]
        if jugados:
            mejor = max(marcador, key=lambda m: m[0])
            codigo = mejor[2]
            resumen = "; ".join(
                f"{et}={'roto' if p == float('-inf') else f'{p:g}'}"
                for p, et, _ in marcador)
            acta.append(("torneo", "🏆 TORNEO (v0.8.2): " + resumen +
                         f". Se conserva el borrador '{mejor[1]}'."))
    return codigo, acta
