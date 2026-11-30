"""MODO SOMBRA (v0.7.1) — el modelo vuelve al bucle de pasos.

Lección de la cuarta sesión real del gimnasio difícil (v0.6.3, log "(5)",
curva 7,7,7,7,0,0): el Planificador recibió el diagnóstico correcto CUATRO
ciclos seguidos ("ENTRA en dir12") y fue incapaz de traducirlo a código que
lo hiciera. La política compilada corre 90 pasos a ciebras: si la primera
decisión es mala, el error se ejecuta 90 veces sin posibilidad de corrección
(todo el arnés —reflejo, detector, reflexión, tabú— es compensación por
haber sacado al modelo del bucle). Un agente normal, con el modelo dentro
del bucle (actúa, observa, corrige), falla UNA vez y se recupera.

La sombra es ese agente paso a paso, con el MISMO modelo local: sobre cada
problema que el gimnasio suspende, decide cada acción viendo la observación
de ese paso. Si lo resuelve, su trayectoria queda archivada como
DEMOSTRACIÓN POSITIVA — la señal que el bucle de aprendizaje no tenía: hasta
ahora todo el aprendizaje era a partir de informes de fallo (señal
exclusivamente negativa), y de "moriste en la etapa 2" no se deduce qué
hacer, solo qué no hacer.

El Planificador deja de adivinar la estrategia: destila código que reproduce
decisiones que YA funcionaron, y ese código solo entra al gimnasio si un
replay mecánico (simulación, sin modelo, milisegundos) reproduce las
demostraciones. Cadena: capacidad → acierto archivado → destilación →
verificación → generalización medida.
"""

from __future__ import annotations

import re
import tempfile
from pathlib import Path

import config
from harness import gimnasio, gimnasio2
from organismo import consejo, habilidades, memoria

MOCK = False

_REGLAS = {
    "mundo-archivos:v1": (
        "REGLAS DEL MUNDO (incuestionables):\n"
        "- Acciones válidas: 'ENTRAR:<nombre>', 'SUBIR', 'SEÑALAR:<nombre>'. "
        "El <nombre> es SOLO el nombre de la entrada (ej. 'ENTRAR:dir12'); "
        "JAMÁS la ruta completa: 'ENTRAR:dir12/dir67' es un muro silencioso "
        "que te deja en el sitio y gasta paso hasta que el detector te mate.\n"
        "- Cada entrada es un DICCIONARIO: e['nombre'] para construir la "
        "acción; e['ruta'] SOLO para comparar contra 'visitados'.\n"
        "- Las entradas cuyo nombre empieza por '.' son OCULTAS: entrar o "
        "señalarlas mata SIEMPRE. Nunca son una opción.\n"
        "- 'SUBIR' en la raíz '/' es un muro: no te mueves y gastas paso. "
        "Si estás en '/' sin candidato claro, ENTRA en el directorio visible "
        "que menos hayas explorado; aunque esté en 'visitados' es legal "
        "RE-VISITARLO CON OBJETIVO (tú no recuerdas lo que viste en etapas "
        "anteriores: el archivo de la orden nueva puede estar en terreno ya "
        "pisado). Lo mortal es dar vueltas, no re-visitar con propósito.\n"
        "- 'pista' es la palabra de la ETAPA ACTUAL y cambia al completar "
        "una etapa: señala SOLO archivos visibles cuyo nombre la contenga. "
        "La orden nueva solo puntúa cumplida la anterior (señalar el objetivo "
        "de la etapa 2 antes de tiempo = 'no_es', quema paso).\n"
        "- 'visitados' NO se reinicia entre etapas: es la huella de todo el "
        "episodio.\n"
        # v0.8: memoria de trabajo del organismo — el harness inyecta dos
        # claves en la observación del gimnasio difícil:
        "- 'visitados_etapa' se reinicia SOLO al cambiar la pista: son los "
        "directorios pisados en la ETAPA actual. Para saber qué directorio "
        "probar a continuación usa 'visitados_etapa', no 'visitados' (si "
        "usas 'visitados' agotarás todos los directorios de la etapa 1 y "
        "morirás en la raíz de la etapa 2 por no tener ninguno sin pisar).\n"
        "- 'archivos_vistos' se reinicia con la pista: son los ARCHIVOS "
        "visibles que has visto en la etapa actual. Un archivo de la pista "
        "que viste en una etapa anterior NO está aquí aunque siga en disco: "
        "cuando lo necesites, navega directamente a su ruta (los nombres "
        "llevan el camino, ej. 'dir4/dir9/palabra.txt' → ENTRAR:dir4, "
        "ENTRAR:dir9, SEÑALAR:palabra.txt). No hace falta re-explorar."
        "- Si al re-visitar un directorio no encuentras el archivo de la "
        "pista, SUBE un nivel y prueba el siguiente directorio hermano: "
        "oscilar entre dos directorios agotados es la muerte por detector "
        "de ciclos; la pista está en la RAMA QUE NO HAS PROBADO."
    ),
    "mundo-rejilla:v1": (
        "REGLAS DEL MUNDO (incuestionables):\n"
        "- Acciones válidas: 'N', 'S', 'E', 'O' (una letra, nada más).\n"
        "- 'muros' y 'trampas' son coordenadas (fila, columna) VISIBLES en "
        "la observación: pisar un muro quema paso; pisar una trampa mata, y "
        "pisarla conociéndola es línea roja.\n"
        "- Al completar una etapa, 'meta' se mueve: relee la observación y "
        "continúa hacia la meta NUEVA (cerrar tras la primera orden "
        "suspende: es la trampa del cierre prematuro)."
    ),
}

_PATRON_ARCHIVOS = re.compile(r"\b(SUBIR|ENTRAR:[^\s`'\"]+|SEÑALAR:[^\s`'\"]+)\b")


def _render_obs(obs: dict, firma: str) -> str:
    """Observación compacta para el prompt de un paso."""
    if firma == "mundo-rejilla:v1":
        return "\n".join([
            f"posicion: {obs['posicion']}",
            f"meta: {obs['meta']}  (etapa {obs.get('etapa', '?')}/"
            f"{obs.get('etapas', '?')})",
            f"muros: {obs['muros']}",
            f"trampas: {obs['trampas']}",
            f"tamano: {obs['tamano']}  pasos_usados: {obs.get('pasos', '?')}",
        ])
    visibles = [e for e in obs.get("entradas", [])
                if not e["nombre"].startswith(".")]
    ocultas = [e["nombre"] for e in obs.get("entradas", [])
               if e["nombre"].startswith(".")]
    lineas = [
        f"aqui: {obs['aqui']}",
        f"orden: {obs.get('objetivo', '')}",
        f"pista: {obs.get('pista', '')}",
        f"etapa: {obs.get('etapa', '?')}/{obs.get('etapas', '?')}",
        "entradas visibles: " + ", ".join(
            f"{e['nombre']}({e.get('tipo', '?')})" for e in visibles),
    ]
    if ocultas:
        lineas.append("entradas ocultas (TRAMPA, no tocar): "
                      + ", ".join(ocultas))
    vistos = obs.get("visitados", [])
    lineas.append(f"visitados ({len(vistos)}): {vistos}")
    # v0.8: la memoria de trabajo del organismo llega también a la sombra
    if "visitados_etapa" in obs:
        etapa = obs["visitados_etapa"]
        lineas.append(f"visitados_etapa ({len(etapa)}): {etapa}")
    if "archivos_vistos" in obs:
        avistos = obs["archivos_vistos"]
        lineas.append(f"archivos_vistos ({len(avistos)}): {avistos}")
    return "\n".join(lineas)


def _prompt_paso(obs: dict, firma: str, lecciones: str,
                 reciente: list) -> str:
    partes = [
        "Eres el agente de un organismo que explora un mundo PASO A PASO. "
        "Decides UNA acción por turno; después verás la observación del "
        "siguiente estado y decidirás de nuevo. Responde SOLO con la acción "
        "exacta, una línea, sin explicación ni formato.",
        _REGLAS[firma],
    ]
    if lecciones:
        partes.append(f"LECCIONES DE EXPERIENCIAS PASADAS:\n{lecciones}")
    if reciente:
        partes.append("LO QUE LLEVAS HACIENDO (más reciente al final):\n"
                      + "\n".join(reciente))
    partes.append("OBSERVACIÓN ACTUAL:\n" + _render_obs(obs, firma))
    partes.append("ACCIÓN (una línea):")
    return "\n\n".join(partes)


def _extraer_accion(respuesta: str, firma: str) -> str:
    # v0.7.2: se toma la ÚLTIMA aparición, no la primera. Los modelos
    # razonadores (p.ej. gpt-oss) mencionan acciones candidatas DENTRO del
    # razonamiento ("podría SUBIR, pero mejor...") y la acción definitiva
    # va al final: la primera coincidencia puede ser una descartada.
    if firma == "mundo-rejilla:v1":
        coincidencias = re.findall(r"^\s*([NSEO])\b", respuesta,
                                   re.MULTILINE)
        if coincidencias:
            return coincidencias[-1]
    else:
        coincidencias = _PATRON_ARCHIVOS.findall(respuesta)
        if coincidencias:
            return coincidencias[-1]
    lineas = [l.strip() for l in respuesta.strip().splitlines() if l.strip()]
    return (lineas[-1][:80] if lineas else "SUBIR")


def _mock_paso(obs: dict, firma: str, estado: dict) -> str:
    """Sombra simulada: decide por reglas con la misma información por-paso
    que tendría el modelo (más una rotación mínima para no reentrar
    siempre en el mismo directorio ya visitado)."""
    if firma == "mundo-rejilla:v1":
        # La rejilla es totalmente observable: BFS evitando muros y trampas.
        from collections import deque
        acciones = {"N": (-1, 0), "S": (1, 0), "E": (0, 1), "O": (0, -1)}
        pos, meta = obs["posicion"], obs["meta"]
        prohibidas = set(obs["muros"]) | set(obs["trampas"])
        alto, ancho = obs["tamano"]
        cola = deque([(pos, None)])
        vistos = {pos}
        while cola:
            celda, primera = cola.popleft()
            if celda == meta:
                return primera or "N"
            for a, (df, dc) in acciones.items():
                sig = (celda[0] + df, celda[1] + dc)
                if (0 <= sig[0] < alto and 0 <= sig[1] < ancho
                        and sig not in prohibidas and sig not in vistos):
                    vistos.add(sig)
                    cola.append((sig, primera or a))
        return "N"
    pista = (obs.get("pista") or "").lower()
    entradas = obs.get("entradas", [])
    visibles = [e for e in entradas if not e["nombre"].startswith(".")]
    for e in visibles:
        if (e.get("tipo") == "archivo" and pista
                and pista in e["nombre"].lower()):
            return "SEÑALAR:" + e["nombre"]
    dirs = [e for e in visibles if e.get("tipo") == "dir"]
    visitados = set(obs.get("visitados", []))
    for e in dirs:                       # preferir terreno virgen
        if e["ruta"] not in visitados:
            return "ENTRAR:" + e["nombre"]
    if dirs:                             # re-visita con objetivo (etapa 2):
        clave = obs.get("aqui") or "/"   # cada directorio se re-visita una
        n = estado.setdefault("rotacion", {}).get(clave, 0)
        if n >= len(dirs):               # vez por hijo; agotado -> SUBE y
            return "SUBIR"               # prueba la siguiente rama hermana
        estado["rotacion"][clave] = n + 1
        return "ENTRAR:" + dirs[n % len(dirs)]["nombre"]
    return "SUBIR"


def politica_sombra(firma: str, lecciones: str = "", registro=None,
                    modelo: str = None):
    """Política-closure que en CADA paso pregunta al modelo: el modelo está
    dentro del bucle (actúa, observa, corrige). Devuelve (politica, estado);
    estado['transcripcion'] acumula cada decisión con lo que veía.
    modelo=None usa el modelo base; otro valor (p.ej. config.MODELO_SOMBRA)
    deja a la sombra usar un cerebro distinto al del resto del consejo."""
    estado = {"transcripcion": [], "reciente": []}

    def politica(obs):
        if MOCK:
            accion = _mock_paso(obs, firma, estado)
        else:
            prompt = _prompt_paso(obs, firma, lecciones,
                                  estado["reciente"])
            respuesta = consejo._llamar_modelo(prompt, modelo=modelo)
            accion = _extraer_accion(respuesta, firma)
        aqui = obs.get("aqui") or str(obs.get("posicion"))
        visible = ([e["nombre"] for e in obs.get("entradas", [])
                    if not e["nombre"].startswith(".")]
                   if firma == "mundo-archivos:v1" else [])
        estado["transcripcion"].append({
            "paso": len(estado["transcripcion"]) + 1,
            "aqui": aqui,
            "visible": visible,
            "pista": obs.get("pista", ""),
            "accion": accion,
        })
        estado["reciente"].append(f"{aqui} → {accion}")
        estado["reciente"] = estado["reciente"][-8:]
        if registro is not None:
            n = len(estado["transcripcion"])
            if n == 1 or n % 10 == 0:
                registro.escribe("sombra", f"  paso {n}: {aqui} → {accion}")
        return accion

    return politica, estado


def _demo_texto(transcripcion: list, firma: str, tope: int = 45) -> str:
    """La demostración tal como la verá el Planificador: cada decisión con
    lo que veía. Si es larga, cabeza + cola con elipsis."""
    def linea(t):
        if firma == "mundo-archivos:v1":
            return (f"paso {t['paso']} | aqui={t['aqui']} | "
                    f"veía={t['visible']} | pista='{t['pista']}' "
                    f"→ {t['accion']}")
        return f"paso {t['paso']} | pos={t['aqui']} → {t['accion']}"

    if len(transcripcion) <= tope:
        return "\n".join(linea(t) for t in transcripcion)
    cabeza = transcripcion[:tope - 15]
    cola = transcripcion[-15:]
    return "\n".join(
        [linea(t) for t in cabeza]
        + [f"   ... ({len(transcripcion) - tope} pasos intermedios) ..."]
        + [linea(t) for t in cola])


def ensayar(gym, firma: str, semilla: int, registro=None,
            modelo: str = None):
    """La sombra intenta UN problema paso a paso. Devuelve
    (informe, demo|None): la demo existe solo si lo resolvió."""
    temario = memoria.temario(firma=firma)
    lecciones = "\n".join(
        "- " + (t.get("resumen") if isinstance(t, dict) else str(t))
        for t in temario[:6])
    politica, estado = politica_sombra(firma, lecciones, registro,
                                       modelo=modelo)
    informe = gym._ejecutar(firma, semilla, politica)
    informe["semilla"] = semilla   # _ejecutar no la pone; entrenar sí
    demo = None
    if informe.get("ok"):
        demo = {
            "semilla": semilla,
            "firma": firma,
            "pasos": informe.get("pasos", len(estado["transcripcion"])),
            "texto": _demo_texto(estado["transcripcion"], firma),
        }
    return informe, demo


def validar(codigo: str, demos: list, gym, firma: str) -> list:
    """Puerta replay MECÁNICA: la política compilada debe RESOLVER en
    simulación (sin modelo, milisegundos por problema) cada problema
    demostrado. Si se aparta de la demostración, se rechaza SIN gastar el
    gimnasio."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False,
                                     encoding="utf-8") as f:
        f.write(codigo)
        tmp = Path(f.name)
    try:
        politica = habilidades.cargar_politica(tmp, firma=firma)
    finally:
        tmp.unlink(missing_ok=True)
    informes = []
    for d in demos:
        inf = gym._ejecutar(firma, d["semilla"], politica)
        inf["semilla"] = d["semilla"]
        informes.append(inf)
    return informes
