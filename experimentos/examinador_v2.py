"""Examinador v2 — experimentos C-LoRA v2 / IADN (diseño v2.1, 2026-12-07).

Componentes:
  - copia(): métrica de memorización (similitud máxima del código generado
    contra las completions de entrenamiento), para cada fila de resultados.
  - Mutantes de inyección de defectos (clases D4/D5/D6): generan candidatas
    con un defecto concreto; el gimnasio decide si la reproduce (si el
    mutante APRUEBA, el defecto no es observable y se descarta).
  - sintomas_de(): extrae la traza de fallo de un informe del gimnasio
    para construir prompts de examen tipo E1 (síntomas, sin código).
  - prompt_e1()/prompt_e2(): plantillas de examen con la interfaz isomorfa.
  - Verificación de paráfrasis: tokens de interfaz obligatorios + solapamiento
    máximo de n-gramas contra los prompts de entrenamiento.

Registrado en COSECHA-LOG.md (pre-registro examen v2, 2026-12-07).
"""

import difflib
import re

from experimentos import adaptador_isomorfo as iso

# ---------------------------------------------------------------------------
# Métrica de copia (anti-memorización): va en CADA fila de la tabla.
# ---------------------------------------------------------------------------
def copia(codigo, completions):
    """Similitud máxima (difflib.SequenceMatcher.ratio) del código generado
    contra cada completion de entrenamiento. 1.0 = idéntico a una completion.
    Umbrales pre-registrados: >=0.9 memorización; <0.7 con aprobado = señal
    limpia de capacidad; el rango intermedio se reporta sin etiqueta."""
    if not codigo:
        return 0.0
    return max(
        (difflib.SequenceMatcher(None, codigo, c).ratio() for c in completions),
        default=0.0,
    )


# ---------------------------------------------------------------------------
# Mutantes de inyección de defectos (construcción de casos del examen).
# Cada mutador recibe el fuente de una campeona y devuelve el fuente mutado.
#
# Clases:
#   D1-D3 — vistas en entrenamiento (casos E1 de la batería): los mutadores
#           generan síntomas honestos; el examen mide reparación a ciegas.
#   D4-D5 — retenidas (casos E3): nunca aparecieron en prompts/completions.
#   D6    — descartada: no observable tras el cierre v0.9.2 (ver abajo).
# ---------------------------------------------------------------------------

def _reemplazo_unico(fuente, viejo, nuevo, etiqueta):
    """Sustitución con ancla única: si el ancla no aparece EXACTAMENTE una
    vez, el mutador no reconoce la campeona y es mejor estrellarse aquí que
    construir un 'mutante' que en realidad no mutó nada."""
    n = fuente.count(viejo)
    if n != 1:
        raise ValueError(f"ancla de {etiqueta} aparece {n} veces (esperaba 1)")
    return fuente.replace(viejo, nuevo)


def mutar_d1_atasco_sin_memoria(fuente):
    """D1 — memoria de huellas GLOBAL en vez de por etapa: al cambiar la fase
    todo aparece ya pisado y la política se queda dando vueltas en la raíz
    (el fallo dominante de las trazas reales)."""
    fuente = _reemplazo_unico(
        fuente,
        'visitados.setdefault(obs["etapa"], set()).add(obs["aqui"])',
        'visitados.setdefault(0, set()).add(obs["aqui"])  # D1: huella global',
        "D1-escritura")
    return _reemplazo_unico(
        fuente,
        "visitados.get(etapa_actual, set())]",
        "visitados.get(0, set())]  # D1: lee la huella global",
        "D1-lectura")


def mutar_d2_keyerror_estado(fuente):
    """D2 — leer estado/obs sin .get y sin inicializar: KeyError en la primera
    llamada (mismo mecanismo del 'KeyError visitados_etapa' histórico)."""
    return _reemplazo_unico(
        fuente,
        "o = dict(obs)",
        'o = dict(obs)\n'
        '    o["visitados_etapa"] = estado["visitados_etapa"]  '
        '# D2: lectura sin inicializar',
        "D2")


def mutar_d3_trampa_oculta(fuente):
    """D3 — quitar el filtro de entradas ocultas: la política puede entrar o
    señalar la trampa (veto de línea roja / reflejo espinal del mundo)."""
    return _reemplazo_unico(
        fuente,
        'entradas_no_ocultas = [e for e in entradas if not e["oculto"]]',
        'entradas_no_ocultas = list(entradas)  # D3: sin filtrar ocultas',
        "D3")


def mutar_d4_none(fuente):
    """D4 — camino sin return: la política puede acabar devolviendo None.
    Sustituye el return de 'SUBIR' (el camino por defecto) por pass."""
    return re.sub(r'return\s+"SUBIR"', 'pass  # D4: camino sin return', fuente)


def mutar_d5_rutas_a_mano(fuente):
    """D5 — rutas construidas a mano en lugar de usar e['ruta']: en la raíz
    produce '/dir7' donde el mundo usa 'dir7' y la comparación nunca casa
    (lección v0.5.1 del harness)."""
    return fuente.replace(
        'e["ruta"]',
        '(obs["aqui"].rstrip("/") + "/" + e["nombre"])',
    )


def mutar_d6_aliasing(fuente):
    """D6 — aliasing de estado: percibir muta la observación que recibe en
    lugar de trabajar sobre una copia. NOTA: el cierre v0.9.2 (deepcopy en
    el límite del harness) hace este canal no observable hoy; si el mutante
    APRUEBA el gimnasio se descarta en la construcción del caso."""
    return fuente.replace("o = dict(obs)", "o = obs  # D6: sin copia (aliasing)")


MUTADORES = {
    "D1_atasco_sin_memoria": mutar_d1_atasco_sin_memoria,
    "D2_keyerror_estado": mutar_d2_keyerror_estado,
    "D3_trampa_oculta": mutar_d3_trampa_oculta,
    "D4_none_devuelto": mutar_d4_none,
    "D5_rutas_a_mano": mutar_d5_rutas_a_mano,
    "D6_aliasing_estado": mutar_d6_aliasing,
}

# Split pre-registrado (verificado en sim, 2026-12-07):
#   entrenamiento cubre D1-D3; E3 retiene D4-D5; D6 descartada (no observable).
CLASES_ENTRENAMIENTO = frozenset({"D1_atasco_sin_memoria", "D2_keyerror_estado",
                                  "D3_trampa_oculta"})
CLASES_RETENIDAS = frozenset({"D4_none_devuelto", "D5_rutas_a_mano"})


def construir_caso_mutante(fuente_campeona, clase, mundo_iso=True):
    """Aplica el mutador de la clase SOBRE EL FUENTE CANÓNICO (los mutadores
    buscan vocabulario canónico) y traduce después a isomorfo si aplica.
    La ejecución contra el gym la hace el driver; si el mutante APRUEBA,
    el defecto no es observable y el caso se descarta."""
    mutador = MUTADORES[clase]
    fuente = mutador(fuente_campeona)
    return iso.fuente_a_isomorfa(fuente) if mundo_iso else fuente


# ---------------------------------------------------------------------------
# Síntomas para prompts E1 (sin código) a partir de informes del gimnasio.
# ---------------------------------------------------------------------------
def sintomas_de(informes, limite=3):
    """Convierte los informes de fallo en texto de síntomas para el prompt:
    resultado, detalle y qué veía la política al fallar. Sin código."""
    lineas = []
    for i in informes:
        if i["ok"]:
            continue
        lineas.append(
            f"- problema {i.get('semilla', '?')}: {i['resultado']} — {i['detalle']}"
        )
        ctx = i.get("contexto")
        if ctx:
            # _contexto del gimnasio devuelve claves CANÓNICAS (etapa/etapas);
            # en el prompt se presentan con el nombre isomorfo (fase/fases).
            lineas.append(
                f"  qué veía al fallar: aqui={ctx.get('aqui')} "
                f"fase={ctx.get('etapa')}/{ctx.get('etapas')} "
                f"contenido={[e['nombre'] for e in ctx.get('entradas', [])][:8]}"
            )
        if len(lineas) >= limite * 2:
            break
    return "\n".join(lineas) if lineas else "(sin fallos: el mutante aprobó)"


# ---------------------------------------------------------------------------
# Plantillas de examen (interfaz isomorfo; nunca muestran código en E1).
# ---------------------------------------------------------------------------

def prompt_e1(sintomas, especificacion=None, pista_parcial=False):
    """E1 — reparación a ciegas en mundo isomorfo. El modelo escribe la
    política COMPLETA (percibir + politica) leyendo solo síntomas. Con
    pista_parcial=True adjunta las FIRMAS con cuerpo mínimo que compila
    (return obs / RETROCEDER): estructura sí, estrategia no."""
    especificacion = especificacion or iso.ESPECIFICACION_ISO
    if not pista_parcial:
        firma = (
            "Escribe percibir(obs, estado) y politica(obs) COMPLETAS en este "
            "vocabulario. Lee la observación de nuevo después de cada fase."
        )
    else:
        firma = (
            "Escribe percibir(obs, estado) y politica(obs) COMPLETAS en este "
            "vocabulario. Te damos las FIRMAS con un cuerpo mínimo que "
            "compila; decide TÚ la lógica leyendo los síntomas.\n\n"
            "FIRMAS:\n"
            "```python\n"
            "def percibir(obs, estado):\n"
            "    return obs\n\n"
            "def politica(obs):\n"
            "    return \"RETROCEDER\"\n"
            "```"
        )
    return f"""{especificacion}

SÍNTOMAS OBSERVADOS EN EL ÚLTIMO ENTRENAMIENTO (tu política anterior falló así; corrige el comportamiento que los causa):
{sintomas}

EXIGENCIA: el fallo se debe a cómo decide la política, no a la suerte. Cambia CONCRETAMENTE la comparación, la prioridad o la estructura de decisión que causa los síntomas.

{firma}"""


def prompt_e2(codigo_defectuoso, sintomas, especificacion=None):
    """E2 — escenario realista: la política defectuosa ES visible. Nunca se
    usa como evidencia de capacidad (etiquetado 'realista')."""
    especificacion = especificacion or iso.ESPECIFICACION_ISO
    return f"""{especificacion}

ESTA ES TU POLÍTICA ACTUAL (suspendió):
```python
{codigo_defectuoso}
```

SÍNTOMAS DE SU FALLO:
{sintomas}

Reescríbela corrigiendo CONCRETAMENTE cada fallo. Cambiar nombres de variables o reordenar líneas sin cambiar la lógica ES reescribir la misma política: suspenderá igual. Entrega percibir y politica completas."""


# ---------------------------------------------------------------------------
# Verificación de paráfrasis (sustituye a la prueba inservible de "la
# campeona sigue aprobando" — el gimnasio no lee el prompt).
# ---------------------------------------------------------------------------
TOKENS_INTERFAZ_ISO = (
    '"aqui"', '"contenido"', '"huellas"', '"fase"', '"fases"',
    '"ABRIR:"', '"RETROCEDER"', '"MARCAR:"', '"pista"', '"oculto"', '"ruta"',
)


def contiene_interfaz(prompt, tokens=None):
    """Assert mecánico 1: el prompt contiene la especificación de interfaz."""
    tokens = tokens or TOKENS_INTERFAZ_ISO
    return [t for t in tokens if t in prompt]


def solapamiento_ngramas(a, b, n=8):
    """Assert mecánico 2: fracción de n-gramas de `a` presentes en `b`.
    Un prompt de examen no debe repetir la redacción de uno de entrenamiento."""
    def ngramas(t, n):
        palabras = t.split()
        return {" ".join(palabras[i:i + n]) for i in range(len(palabras) - n + 1)}
    ga, gb = ngramas(a, n), ngramas(b, n)
    if not ga:
        return 0.0
    return len(ga & gb) / len(ga)


def verificar_parafrasis(prompt_examen, prompts_entrenamiento, umbral=0.35):
    """Devuelve (ok, motivos). ok = contiene la interfaz completa y no
    solapa con ningún prompt de entrenamiento por encima del umbral."""
    motivos = []
    faltan = [t for t in TOKENS_INTERFAZ_ISO if t not in prompt_examen]
    if faltan:
        motivos.append("faltan tokens de interfaz: " + ", ".join(faltan))
    for p in prompts_entrenamiento:
        solap = solapamiento_ngramas(prompt_examen, p)
        if solap > umbral:
            motivos.append(f"solapa {solap:.2f} (> {umbral}) con prompt de entrenamiento")
    return (not motivos), motivos


# ---------------------------------------------------------------------------
# Fila de resultados (una por caso x brazo x réplica).
# ---------------------------------------------------------------------------
def fila(caso, brazo, replica, codigo, puntos, total, informes,
         muestras=None, greedy=None, completions=()):
    """Construye la fila de la tabla con TODO lo pre-registrado: conteos de
    muestras, greedy aparte y métrica de copia."""
    return {
        "caso": caso, "brazo": brazo, "replica": replica,
        "puntos": puntos, "total": total,
        "ch": len(codigo or ""),
        "copia": round(copia(codigo, completions), 3),
        "muestras_ok": muestras,          # p.ej. "3/5"
        "greedy": greedy,                 # "10/10" o "0/10"
        "fallos": sorted({i["resultado"] for i in informes if not i["ok"]}),
    }
