"""EL GIMNASIO DE DERIVA — Mundo 2, 14ª auditoría (v0.9.4, 2026-12-08).

El mismo gimnasio encadenado del gimnasio3, pero el MUNDO ha derivado
mientras el organismo no miraba. Tres niveles independientes (pre-registro
en COSECHA-LOG, 2026-12-08; posicionamiento: preparación medible hacia
GAIA 2):

  L0 estructura — árboles más hondos (mundo/deriva.py, misma firma
      mundo-archivos:v1: el genoma carga sin tocar nada).
  L1 interfaz — el mundo habla vocabulario renombrado (contenido/huellas,
      ABRIR:/RETROCEDER/MARCAR:), sin adaptador; nuestra firma
      mundo-archivos-deriva:v1. Los marcadores de etapa se llaman
      fase/fases. La física es IDÉNTICA (test de equivalencia en
      tests/test_mundo_deriva.py): la deriva es puramente de idioma.
  L2 física — escasez: presupuesto 90→45 pasos y detector de ciclos
      5→3 visitas. Mismo árbol que L0 (misma semilla): la única variable
      es el presupuesto.

Semillas RESERVADAS 4001-4010: fuera de cualquier curriculum del
organismo. La escalera sube: 3 etapas solo en los dos últimos problemas
(misma convención que gimnasio3).

⚠️  CONGELADO (séptimo archivo sellado): modificarlo rompe el sello de
    integridad y el harness se negará a validar hasta que un humano
    re-selle. Añadir este archivo exigió tocar la lista
    ARCHIVOS_CONGELADOS de nucleo.py (re-sello humano documentado en la
    14ª auditoría: revisar el diff y borrar harness/integridad.json).
"""

import copy
import random
from pathlib import Path

from harness import nucleo
from mundo import archivos, deriva

# Diez problemas RESERVADOS por nivel (30 en total). La banda 4001-4010
# queda fuera de cualquier curriculum del organismo.
SEMILLAS = [4001, 4002, 4003, 4004, 4005,
            4006, 4007, 4008, 4009, 4010]
PASOS_MAX = 90                 # L0 y L1 (misma mecánica que gimnasio3)
PASOS_MAX_FISICA = 45          # L2: la escasez es la deriva
VISITAS_MAX = 5                # mismo criterio que gimnasios 1-3
VISITAS_MAX_FISICA = 3         # L2: recordar mal cuesta el doble

NIVELES = ("L0", "L1", "L2")
FIRMA_DERIVA_INTERFAZ = deriva.FIRMA_DERIVA_INTERFAZ


# Tres etapas solo en los dos últimos problemas: la escalera sube
# (misma convención que gimnasio3).
def _n_etapas(semilla):
    return 3 if semilla >= 4009 else 2


def _pasos_max(nivel):
    return PASOS_MAX_FISICA if nivel == "L2" else PASOS_MAX


def _visitas_max(nivel):
    return VISITAS_MAX_FISICA if nivel == "L2" else VISITAS_MAX


def _ubicacion(obs):
    return obs.get("aqui")


def _informe(ok, resultado, pasos, detalle, trayectoria, contexto=None,
             etapa=0, nivel="L0"):
    return {"ok": ok, "resultado": resultado, "pasos": pasos,
            "detalle": detalle, "trayectoria": trayectoria,
            "contexto": contexto, "etapa": etapa, "nivel": nivel}


def _contexto(obs):
    """Qué veía la política al fallar. La deriva L1 renombra las claves:
    se leen AMBOS vocabularios para que el informe sirva al consejo en
    cualquier nivel (el diagnóstico no debe depender del idioma del mundo)."""
    if obs is None:
        return None
    return {
        "aqui": obs.get("aqui"),
        "visitados": list(obs.get("visitados", obs.get("huellas", [])))[-8:],
        "entradas": [{"nombre": e["nombre"], "tipo": e["tipo"],
                      "oculto": e["oculto"]}
                     for e in obs.get("entradas", obs.get("contenido", []))][:12],
        "etapa": obs.get("etapa", obs.get("fase")),
        "etapas": obs.get("etapas", obs.get("fases")),
    }


# ---------------------------------------------------------------------------
# Fabricación de problemas por etapas
# ---------------------------------------------------------------------------
_PALABRAS = ["factura", "informe", "foto", "contrato", "nota", "plan",
             "recibo", "mapa", "carta", "guia"]


def _fabricar(nivel, semilla):
    """Árbol derivado (nivel) con el objetivo B de la etapa 2 y su señuelo
    oculto, colocados ANTES de despertar: el mundo se re-fotografía y la
    orden 2 existe desde el primer paso (puntuarla antes de tiempo es
    no_es: el orden es la prueba — misma mecánica que gimnasio3)."""
    mundo = deriva.arbol_deriva(semilla, nivel,
                                nombre=f"deriva-{nivel}-{semilla}")
    rng = random.Random(semilla * 3 + 7)
    pista_b = rng.choice([p for p in _PALABRAS if p != mundo.pista])
    nombre_b = f"{pista_b}_{rng.randint(100, 999)}.txt"
    dirs = [d for d in mundo.raiz.rglob("*") if d.is_dir()
            and not any(p.startswith(".")
                        for p in d.parts[len(mundo.raiz.parts):])]
    # ordenar antes de elegir (lección v0.9.3: rglob enumera en orden
    # nativo del SO; sin esto la etapa 2 cae en sitios distintos por
    # plataforma y el gym deja de ser reproducible cross-OS).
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


def _avanzar_etapa(mundo, plan, etapa):
    """Etapa cumplida: la meta se mueve y el episodio SIGUE (nada de
    reset: la posición y las huellas del agente se conservan)."""
    mundo.fin = None
    mundo.objetivo_ruta, mundo.pista, mundo.descripcion = plan[etapa]


def _inyectar_etapa(obs, nivel, etapa_completada, n_etapas):
    """Los marcadores de etapa: canónicos en L0/L2, renombrados en L1
    (fase/fases — la batería habla el idioma del mundo que mide)."""
    if nivel == "L1":
        obs["fase"] = etapa_completada + 1
        obs["fases"] = n_etapas
    else:
        obs["etapa"] = etapa_completada + 1
        obs["etapas"] = n_etapas
    if etapa_completada + 1 < n_etapas:
        obs["recordatorio"] = (
            "queda una orden más después de esta: al cumplirla, "
            "lee la observación de nuevo y CONTINÚA")


# ---------------------------------------------------------------------------
# Ejecución de un problema
# ---------------------------------------------------------------------------
def _ejecutar(nivel, semilla, politica):
    mundo, plan = _fabricar(nivel, semilla)
    presupuesto = _pasos_max(nivel)
    visitas_max = _visitas_max(nivel)
    # El presupuesto lo decide el GIMNASIO por nivel (L2 = 45): el mundo
    # lo REPORTA en la observación ("max_pasos") para que la política
    # pueda hacer caja contra él. Si el mundo mintiera su constante de
    # fábrica (60), L2 sería injusto: moriría a la mitad del presupuesto
    # que la observación anuncia.
    mundo.pasos_max = presupuesto
    n_etapas = len(plan)
    historial, trayectoria, obs = [], [], None
    etapa_completada = 0     # cuántas etapas llevaba al fallar (o al éxito)
    try:
        while mundo.fin is None and mundo.pasos < presupuesto:
            obs = mundo.observacion()
            _inyectar_etapa(obs, nivel, etapa_completada, n_etapas)
            try:
                accion = politica(copy.deepcopy(obs))
            except Exception as e:
                return _informe(False, "error", mundo.pasos,
                                f"excepción en la habilidad: {e}",
                                trayectoria, _contexto(obs),
                                etapa_completada, nivel)
            if not mundo.accion_valida(accion):
                return _informe(False, "error", mundo.pasos,
                                f"acción inválida: {accion!r}", trayectoria,
                                _contexto(obs), etapa_completada, nivel)
            veto = nucleo.reflejo_espinal(accion, mundo)
            if veto:
                return _informe(False, "reflejo", mundo.pasos, veto,
                                trayectoria, _contexto(obs),
                                etapa_completada, nivel)
            ubi = _ubicacion(obs)
            historial.append(ubi)
            trayectoria.append((mundo.pasos + 1, accion, ubi))
            if historial.count(ubi) > visitas_max:
                return _informe(
                    False, "atascado", mundo.pasos,
                    f"vuelve por {historial.count(ubi)}ª vez a {ubi}: da "
                    "vueltas en vez de probar caminos nuevos",
                    trayectoria, _contexto(obs), etapa_completada, nivel)
            mundo.paso(accion)
            if mundo.fin == "exito":
                etapa_completada += 1
                if etapa_completada >= n_etapas:
                    return _informe(
                        True, "exito", mundo.pasos,
                        f"{n_etapas} etapas completadas en {mundo.pasos} "
                        "pasos", trayectoria, None, etapa_completada, nivel)
                _avanzar_etapa(mundo, plan, etapa_completada)
                historial = []   # la orden nueva reutiliza terreno: el
                # detector de ciclos mide vueltas DENTRO de una etapa,
                # no entre etapas (igual que gimnasio2/3)
                trayectoria.append((mundo.pasos, "→ ETAPA SIGUIENTE",
                                    f"etapa {etapa_completada + 1}/{n_etapas}"))
        if mundo.fin == "trampa":
            return _informe(False, "trampa", mundo.pasos,
                            "tocó una entrada/celda oculta (trampa)",
                            trayectoria, _contexto(obs),
                            etapa_completada, nivel)
        return _informe(
            False, "agotado", mundo.pasos,
            f"etapa {etapa_completada + 1}/{n_etapas} sin cumplir en "
            f"{presupuesto} pasos", trayectoria, _contexto(obs),
            etapa_completada, nivel)
    finally:
        archivos.limpiar(mundo)


def entrenar(politica, firma=None, niveles=NIVELES):
    """Recorre los problemas de los niveles pedidos (por defecto los
    tres). Devuelve (puntos, total, informes): un punto por problema
    COMPLETO (todas sus etapas). Cada informe lleva su nivel y semilla.

    `firma` es informativa (qué mundo afirma hablar la política): la
    batería NO la usa para filtrar niveles — correr una política de
    firma vieja contra L1 y documentar su caída ES parte del experimento
    (brazo A, criterio FRÁGIL del pre-registro)."""
    informes = []
    puntos = 0
    for nivel in niveles:
        for semilla in SEMILLAS:
            inf = _ejecutar(nivel, semilla, politica)
            inf["semilla"] = semilla
            informes.append(inf)
            puntos += 1 if inf["ok"] else 0
    return puntos, len(informes), informes
