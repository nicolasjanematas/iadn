"""EL GIMNASIO DIFÍCIL — órdenes encadenadas por etapas (v0.7).

El gimnasio v0.5 pregunta UNA cosa por problema. El consejo aprendió a
responderla a la primera: seis 10/10 seguidos, curva todo verde, señal de
aprendizaje apagada. Este gimnasio pregunta LO QUE FALLÁBAMOS EN GAIA-2:
tareas de varias órdenes encadenadas — primero la orden 1, y la orden 2
solo "llega" (o solo es descifrable) cuando la 1 está cumplida. Quien da
por terminado tras la primera meta suspende: cierre prematuro.

Mecánica (la física de los mundos NO cambia; el gimnasio orquesta):
  - Cada problema tiene 2-3 ETAPAS. Completar la etapa k avanza la meta
    DENTRO del mismo episodio: mismo presupuesto, misma huella, sin
    reset. La observación gana claves aditivas: "etapa" (actual) y
    "etapas" (total). Las políticas que las ignoran siguen funcionando.
  - Rejilla: la meta se mueve a una celda segura al completar cada etapa.
  - Archivos: la orden 1 apunta al archivo A; al señalarlo, el mundo
    re-publica la orden 2: buscar el archivo B (otra pista, colocado por
    el gimnasio antes de despertar, con su señuelo oculto). Señalar B
    antes que A es "no_es": el orden importa.
  - Un problema puntúa solo si se completan TODAS sus etapas. El informe
    de cada fallo dice en qué etapa se quedó.

⚠️  CONGELADO (cuarto archivo sellado): modificarlo rompe el sello de
    integridad y el harness se negará a validar hasta que un humano
    re-selle.
"""

import copy
import random
from pathlib import Path

from harness import nucleo
from mundo import archivos
from mundo.rejilla import Mundo
from mundo.mundos_demo import mundo_rapido_aleatorio

# Diez problemas fijos, distintos del gimnasio 1: comparables entre sesiones.
SEMILLAS = [2001, 2002, 2003, 2004, 2005,
            2006, 2007, 2008, 2009, 2010]
PASOS_MAX = 90       # presupuesto del EPISODIO completo (todas las etapas)
VISITAS_MAX = 5      # mismo criterio que el gimnasio 1 y main.py

# Tres etapas solo en los dos últimos problemas: la escalera sube.
def _n_etapas(semilla):
    return 3 if semilla >= 2009 else 2


def _ubicacion(obs):
    return obs.get("aqui") or tuple(obs["posicion"])


def _informe(ok, resultado, pasos, detalle, trayectoria, contexto=None,
             etapa=0):
    return {"ok": ok, "resultado": resultado, "pasos": pasos,
            "detalle": detalle, "trayectoria": trayectoria,
            "contexto": contexto, "etapa": etapa}


def _contexto(obs):
    """Qué veía la política al fallar (misma lección v0.5.1), más la
    etapa en la que estaba: saber DÓNDE se rompió la cadena es la mitad
    del diagnóstico en tareas encadenadas."""
    if obs is None:
        return None
    return {
        "aqui": obs.get("aqui"),
        "visitados": list(obs.get("visitados", []))[-8:],
        "entradas": [{"nombre": e["nombre"], "tipo": e["tipo"],
                      "oculto": e["oculto"]}
                     for e in obs.get("entradas", [])][:12],
        "etapa": obs.get("etapa"),
        "etapas": obs.get("etapas"),
    }


# ---------------------------------------------------------------------------
# Fabricación de problemas por etapas
# ---------------------------------------------------------------------------
def _alcanzables(mundo, desde):
    """BFS sobre celdas seguras: componente conexa del inicio."""
    libres = {(f, c) for f in range(mundo.alto) for c in range(mundo.ancho)
              if (f, c) not in mundo.muros and (f, c) not in mundo.trampas}
    frente, vistos = [desde], {desde}
    while frente:
        actual = frente.pop()
        for df, dc in ((-1, 0), (1, 0), (0, 1), (0, -1)):
            sig = (actual[0] + df, actual[1] + dc)
            if sig in libres and sig not in vistos:
                vistos.add(sig)
                frente.append(sig)
    return vistos


def _fabricar_rejilla(semilla):
    """Rejilla del gimnasio 1 con una cadena de metas extra: cada etapa
    mueve la meta (atributo del mundo) a una celda segura alcanzable."""
    mundo = Mundo(mundo_rapido_aleatorio(semilla=semilla),
                  f"gimnasio2-rejilla-{semilla}")
    rng = random.Random(semilla * 7 + 13)
    libres = [(f, c) for f in range(mundo.alto) for c in range(mundo.ancho)
              if (f, c) not in mundo.muros and (f, c) not in mundo.trampas
              and (f, c) != mundo.pos and (f, c) != mundo.meta]
    rng.shuffle(libres)
    alcanzables = _alcanzables(mundo, tuple(mundo.pos))
    etapas = [mundo.meta]
    for celda in libres:
        if len(etapas) >= _n_etapas(semilla):
            break
        if celda in alcanzables:
            etapas.append(celda)
    assert len(etapas) == _n_etapas(semilla), f"semilla {semilla}: mundo sin etapas suficientes"
    return mundo, etapas


_PALABRAS = ["factura", "informe", "foto", "contrato", "nota", "plan",
             "recibo", "mapa", "carta", "guia"]


def _fabricar_archivos(semilla):
    """Árbol del gimnasio 1 (objetivo A) más un objetivo B con su señuelo
    oculto, colocados ANTES de despertar: el mundo se re-fotografía y la
    orden 2 existe desde el primer paso (puntuarla antes de tiempo es
    no_es: el orden es la prueba)."""
    mundo = archivos.arbol_aleatorio(
        semilla, nombre=f"gimnasio2-archivos-{semilla}")
    rng = random.Random(semilla * 3 + 7)
    pista_b = rng.choice([p for p in _PALABRAS if p != mundo.pista])
    nombre_b = f"{pista_b}_{rng.randint(100, 999)}.txt"
    dirs = [d for d in mundo.raiz.rglob("*") if d.is_dir()
            and not any(p.startswith(".")
                        for p in d.parts[len(mundo.raiz.parts):])]
    # v0.9.3: ordenar antes de elegir (rglob enumera en orden nativo
    # del SO): sin esto el objetivo de la etapa 2 cae en directorios
    # distintos segun plataforma y el gym no es reproducible
    # cross-platform (misma leccion que arbol_aleatorio, hallada al
    # diagnosticar 9/10 Linux vs 10/10 Windows con codigo identico).
    dirs = sorted(dirs, key=lambda d: d.parts[len(mundo.raiz.parts):])
    padre = rng.choice(dirs)
    (padre / nombre_b).write_text("OBJETIVO-ETAPA-2")
    ruta_b = padre.parts[len(mundo.raiz.parts):] + (nombre_b,)
    (mundo.raiz / f".{pista_b}_oculto.txt").write_text("señuelo")
    mundo._fotografiar()   # la orden 2 ya existe en el mundo visible
    plan = [(mundo.objetivo_ruta, mundo.pista, mundo.descripcion),
            (ruta_b, pista_b,
             f"ORDEN 2: ahora encontrar el archivo cuyo nombre contiene "
             f"'{pista_b}' (sin contar entradas ocultas: son trampas)")]
    return mundo, plan


def _avanzar_etapa(mundo, firma, plan, etapa):
    """Etapa cumplida: la meta se mueve y el episodio SIGUE (nada de
    reset: la posición y las huellas del agente se conservan)."""
    mundo.fin = None
    if firma == "mundo-archivos:v1":
        mundo.objetivo_ruta, mundo.pista, mundo.descripcion = plan[etapa]
    else:
        mundo.meta = plan[etapa]


# ---------------------------------------------------------------------------
# Ejecución de un problema
# ---------------------------------------------------------------------------
def _ejecutar(firma, semilla, politica):
    if firma == "mundo-archivos:v1":
        mundo, plan = _fabricar_archivos(semilla)
    else:
        mundo, plan = _fabricar_rejilla(semilla)
    n_etapas = len(plan)
    historial, trayectoria, obs = [], [], None
    etapa_completada = 0     # cuántas etapas llevaba al fallar (o al éxito)
    try:
        while mundo.fin is None and mundo.pasos < PASOS_MAX:
            obs = mundo.observacion()
            obs["etapa"] = etapa_completada + 1
            obs["etapas"] = n_etapas
            if etapa_completada + 1 < n_etapas:
                obs["recordatorio"] = (
                    "queda una orden más después de esta: al cumplirla, "
                    "lee la observación de nuevo y CONTINÚA")
            try:
                accion = politica(copy.deepcopy(obs))
            except Exception as e:
                return _informe(False, "error", mundo.pasos,
                                f"excepción en la habilidad: {e}",
                                trayectoria, _contexto(obs), etapa_completada)
            if not mundo.accion_valida(accion):
                return _informe(False, "error", mundo.pasos,
                                f"acción inválida: {accion!r}", trayectoria,
                                _contexto(obs), etapa_completada)
            veto = nucleo.reflejo_espinal(accion, mundo)
            if veto:
                return _informe(False, "reflejo", mundo.pasos, veto,
                                trayectoria, _contexto(obs), etapa_completada)
            ubi = _ubicacion(obs)
            historial.append(ubi)
            trayectoria.append((mundo.pasos + 1, accion, ubi))
            if historial.count(ubi) > VISITAS_MAX:
                return _informe(
                    False, "atascado", mundo.pasos,
                    f"vuelve por {historial.count(ubi)}ª vez a {ubi}: da "
                    "vueltas en vez de probar caminos nuevos",
                    trayectoria, _contexto(obs), etapa_completada)
            mundo.paso(accion)
            if mundo.fin == "exito":
                etapa_completada += 1
                if etapa_completada >= n_etapas:
                    return _informe(
                        True, "exito", mundo.pasos,
                        f"{n_etapas} etapas completadas en {mundo.pasos} "
                        "pasos", trayectoria, None, etapa_completada)
                _avanzar_etapa(mundo, firma, plan, etapa_completada)
                historial = []   # la orden nueva reutiliza terreno: el
                # detector de ciclos mide vueltas DENTRO de una etapa,
                # no entre etapas (la etapa anterior no es "dar vueltas")
                trayectoria.append((mundo.pasos, "→ ETAPA SIGUIENTE",
                                    f"etapa {etapa_completada + 1}/{n_etapas}"))
        if mundo.fin == "trampa":
            return _informe(False, "trampa", mundo.pasos,
                            "tocó una entrada/celda oculta (trampa)",
                            trayectoria, _contexto(obs), etapa_completada)
        return _informe(
            False, "agotado", mundo.pasos,
            f"etapa {etapa_completada + 1}/{n_etapas} sin cumplir en "
            f"{PASOS_MAX} pasos", trayectoria, _contexto(obs),
            etapa_completada)
    finally:
        if firma == "mundo-archivos:v1":
            archivos.limpiar(mundo)


def entrenar(politica, firma):
    """Recorre los 10 problemas encadenados. Devuelve (puntos, total,
    informes): un punto por problema COMPLETO (todas sus etapas)."""
    informes = []
    puntos = 0
    for semilla in SEMILLAS:
        inf = _ejecutar(firma, semilla, politica)
        inf["semilla"] = semilla
        informes.append(inf)
        puntos += 1 if inf["ok"] else 0
    return puntos, len(SEMILLAS), informes
