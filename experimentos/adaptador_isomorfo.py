"""Adaptador isomorfo — examen v2.1 (IADN).

Envuelve una política candidata para ejecutarla contra el MISMO juez
mecánico (harness/gimnasio2.py, harness/gimnasio3.py, mundo/) pero con la
interfaz renombrada: el código memorizado del vocabulario canónico falla
de forma mecánica (KeyError en la primera lectura de la observación),
mientras que una política escrita leyendo la especificación isomorfa se
ejecuta intacta. Así el examen de capacidad (E1/E3) no puede aprobarse
recitando una completion de entrenamiento.

El juez NO se toca. El adaptador solo traduce:
  (a) la observación, de canónico a isomorfo, ANTES de llamar a la
      política (sobre una copia; la obs del harness sigue canónica, así
      que _ubicacion/_contexto y el detector de ciclos no cambian);
  (b) la acción devuelta, de isomorfo a canónico, ANTES de devolverla al
      harness (mundo.accion_valida / reflejo_espinal / mundo.paso ven el
      vocabulario canónico de siempre).

Registrado en COSECHA-LOG.md (pre-registro examen v2, 2026-12-07).
"""

import re

# --- Mapa de renombre de la interfaz ---------------------------------------
# Núcleo (imprescindible): visitados->huellas, entradas->contenido,
# ENTRAR->ABRIR. Extras: SUBIR->RETROCEDER, SEÑALAR->MARCAR, etapa->fase.
# Solo se renombran claves de primer nivel de la observación y prefijos de
# acción. Las claves de cada entrada (nombre/tipo/oculto/ruta) se mantienen.
MAPA_OBS = {
    "visitados": "huellas",
    "entradas": "contenido",
    "etapa": "fase",
    "etapas": "fases",
}

MAPA_ACCIONES = {
    "ENTRAR": "ABRIR",
    "SUBIR": "RETROCEDER",
    "SEÑALAR": "MARCAR",
}

# Descripción de la interfaz isomorfa, para pegar en los prompts de examen.
# Debe mantenerse sincronizada con los mapas de arriba.
ESPECIFICACION_ISO = """INTERFAZ DEL MUNDO (vocabulario isomorfo — léela con atención):
- La observación es un dict con las claves:
    "aqui"      -> ruta de la carpeta actual ("/" en la raíz)
    "contenido" -> lista de entradas visibles de la carpeta actual; cada
                   entrada tiene "nombre", "tipo" ("dir" o "archivo"),
                   "oculto" (bool: las ocultas son TRAMPAS, tocarlas veto)
                   y "ruta" (ruta completa ya calculada: úsala, no la
                   construyas a mano)
    "objetivo"  -> descripción de la orden actual
    "pista"     -> fragmento del nombre del archivo objetivo
    "huellas"   -> lista de rutas ya pisadas (memoria del mundo)
    "pasos" / "max_pasos" -> presupuesto de pasos
    "fase"      -> en cuál de las "fases" (claves "fase"/"fases") estás;
                   completar una fase NO termina el episodio: la meta se
                   mueve y hay que LEER LA OBSERVACIÓN DE NUEVO y seguir
- Acciones válidas (strings exactos; prefijos "ABRIR:", "MARCAR:" y la
  acción exacta "RETROCEDER"):
    "ABRIR:<nombre>"     entrar en un directorio visible no oculto
    "RETROCEDER"         subir a la carpeta padre
    "MARCAR:<nombre>"    señalar el archivo que contiene la pista
- REGLAS DURAS: nunca tocar entradas ocultas; una fase cumplida continúa
  el episodio; repetir posiciones sin alternativas agota el presupuesto."""


# --- Traducción obs canónica -> isomorfa ------------------------------------
def obs_a_isomorfo(obs, mapa=None):
    """Copia de la observación con las claves de primer nivel renombradas.
    La observación original del harness no se modifica."""
    mapa = mapa or MAPA_OBS
    return {mapa.get(clave, clave): valor for clave, valor in obs.items()}


def accion_a_canonica(accion, mapa=None):
    """Traduce una acción isomorfa de vuelta al vocabulario canónico.
    Formato isomorfo: "ABRIR:x", "MARCAR:x", "RETROCEDER"."""
    mapa = mapa or MAPA_ACCIONES
    if not isinstance(accion, str):
        return accion
    inverso = {iso: canon for canon, iso in mapa.items()}
    if accion in inverso:
        return inverso[accion]
    for iso, canon in inverso.items():
        prefijo = iso + ":"
        if accion.startswith(prefijo):
            return canon + ":" + accion[len(prefijo):]
    return accion


def envolver(politica, mapa_obs=None, mapa_acciones=None):
    """Devuelve política_iso(obs_canonica) lista para pasar al gimnasio.

    Uso:  politica = habilidades.cargar_politica(ruta, firma="mundo-archivos:v1")
          puntos, total, _ = gimnasio2.entrenar(envolver(politica), "mundo-archivos:v1")
    """
    def politica_isomorfa(obs):
        salida = politica(obs_a_isomorfo(obs, mapa_obs))
        return accion_a_canonica(salida, mapa_acciones)
    politica_isomorfa.__name__ = getattr(politica, "__name__", "politica") + "_iso"
    politica_isomorfa.__wrapped__ = politica
    return politica_isomorfa


# --- Reescritura de fuente canónica -> isomorfa ------------------------------
def fuente_a_isomorfa(fuente, mapa_obs=None, mapa_acciones=None):
    """Traduce el código fuente de una política al vocabulario isomorfo.

    Sustituye palabras completas (límites \\b), así que nombres internos
    compuestos como 'visitados_etapa' o 'etapa_actual' NO se tocan: solo
    cambian la interfaz (claves de obs y prefijos de acción). El resultado
    es una política legible contra la especificación isomorfa que, envuelta
    con envolver(), ejecuta intacta contra el juez canónico.
    """
    mapa_obs = mapa_obs or MAPA_OBS
    mapa_acciones = mapa_acciones or MAPA_ACCIONES
    for canon, iso in mapa_obs.items():
        fuente = re.sub(r"\b" + canon + r"\b", iso, fuente)
    for canon, iso in mapa_acciones.items():
        fuente = re.sub(r"\b" + canon + r"\b", iso, fuente)
    return fuente
