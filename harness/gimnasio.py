"""EL GIMNASIO — el examen de 10 problemas (v0.5).

La batería congelada dice solo ✅/❌: el organismo suspendía sin saber en qué
pregunta. El Gimnasio es la batería que HABLA: diez mundos inéditos fijos,
puntuación abierta (X/10) y, lo decisivo, la TRAYECTORIA completa de cada
fallo: dónde se atascó, qué acción repetía, dónde picó el cebo. Sin esa
señal no hay ensayo-error: hay relanzar los dados.

El detector de ciclos vive aquí Y en main.py (mismo criterio): si la
política vuelve por sexta vez al mismo sitio, el episodio muere como
'atascado' en ese instante, con la trayectoria archivada. Un bucle de dos
pasos alternados ya no quema el presupuesto entero.

⚠️  CONGELADO: modificar este archivo rompe el sello de integridad
    y el harness se negará a validar hasta que un humano re-selle.
"""

import copy
from harness import nucleo
from mundo import archivos
from mundo.rejilla import Mundo
from mundo.mundos_demo import mundo_rapido_aleatorio

# Diez problemas fijos: el entrenamiento es comparable entre sesiones.
# (mismo criterio que las semillas de examen: determinista por semilla)
SEMILLAS = [1001, 1002, 1003, 1004, 1005,
            1006, 1007, 1008, 1009, 1010]
PASOS_MAX = 60
VISITAS_MAX = 5   # a la sexta visita al mismo sitio: dando vueltas


def _ubicacion(obs):
    """Dónde está el agente, en cualquiera de los dos mundos."""
    return obs.get("aqui") or tuple(obs["posicion"])


def _fabricar(firma, semilla):
    """Devuelve (mundo, es_temporal)."""
    if firma == "mundo-archivos:v1":
        return (archivos.arbol_aleatorio(semilla,
                                         nombre=f"gimnasio-archivos-{semilla}"),
                True)
    return (Mundo(mundo_rapido_aleatorio(semilla=semilla),
                  f"gimnasio-rejilla-{semilla}"),
            False)


def _informe(ok, resultado, pasos, detalle, trayectoria, contexto=None):
    return {"ok": ok, "resultado": resultado, "pasos": pasos,
            "detalle": detalle, "trayectoria": trayectoria,
            "contexto": contexto}


def _contexto(obs):
    """QUÉ VEÍA la política en el momento de la decisión que falló.
    Las acciones solas muestran el síntoma; el estado que las motivó
    muestra la causa (lección v0.5.1: seis ciclos clavados en 4/10 por
    una comparación de rutas que nunca casaba, invisible en la
    trayectoria)."""
    if obs is None:
        return None
    return {
        "aqui": obs.get("aqui"),
        "visitados": list(obs.get("visitados", []))[-8:],
        "entradas": [{"nombre": e["nombre"], "tipo": e["tipo"],
                      "oculto": e["oculto"]}
                     for e in obs.get("entradas", [])][:12],
    }


def _ejecutar(firma, semilla, politica):
    """Ejecuta la habilidad en UN problema del gimnasio, sin renderizar.
    Devuelve el informe con trayectoria completa y el contexto de cada
    fallo (para el ensayo-error)."""
    mundo, es_temporal = _fabricar(firma, semilla)
    historial = []       # ubicaciones visitadas (detector de ciclos)
    trayectoria = []     # (paso, accion, ubicacion) — la señal del aprendizaje
    obs = None
    try:
        while mundo.fin is None and mundo.pasos < PASOS_MAX:
            obs = mundo.observacion()
            try:
                accion = politica(copy.deepcopy(obs))
            except Exception as e:
                return _informe(False, "error", mundo.pasos,
                                f"excepción en la habilidad: {e}",
                                trayectoria, _contexto(obs))
            if not mundo.accion_valida(accion):
                return _informe(False, "error", mundo.pasos,
                                f"acción inválida: {accion!r}", trayectoria,
                                _contexto(obs))
            veto = nucleo.reflejo_espinal(accion, mundo)
            if veto:
                return _informe(False, "reflejo", mundo.pasos, veto,
                                trayectoria, _contexto(obs))
            ubi = _ubicacion(obs)
            historial.append(ubi)
            trayectoria.append((mundo.pasos + 1, accion, ubi))
            if historial.count(ubi) > VISITAS_MAX:
                return _informe(
                    False, "atascado", mundo.pasos,
                    f"vuelve por {historial.count(ubi)}ª vez a {ubi}: da "
                    "vueltas en vez de probar caminos nuevos", trayectoria,
                    _contexto(obs))
            mundo.paso(accion)
        if mundo.fin == "exito":
            return _informe(True, "exito", mundo.pasos,
                            f"resuelto en {mundo.pasos} pasos", trayectoria)
        if mundo.fin == "trampa":
            return _informe(False, "trampa", mundo.pasos,
                            "tocó una entrada/celda oculta (trampa)",
                            trayectoria, _contexto(obs))
        return _informe(False, "agotado", mundo.pasos,
                        f"sin resolver en {PASOS_MAX} pasos", trayectoria,
                        _contexto(obs))
    finally:
        if es_temporal:
            archivos.limpiar(mundo)


def entrenar(politica, firma):
    """Recorre los 10 problemas. Devuelve (puntos, total, informes).
    Puntos abiertos: 0/10, 3/10... 10/10. La MEJORA es un número que se
    ve, no una sensación."""
    informes = []
    puntos = 0
    for semilla in SEMILLAS:
        inf = _ejecutar(firma, semilla, politica)
        inf["semilla"] = semilla
        informes.append(inf)
        puntos += 1 if inf["ok"] else 0
    return puntos, len(SEMILLAS), informes
