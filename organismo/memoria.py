"""MEMORIA — capas N0 (crudo) y N1 (episodios).

N0 es inmutable y lo escribe el harness (registro_N0.jsonl).
Aquí gestionamos N1: episodios destilados con su resultado y su porqué.
Los fallos no son basura: son el mapa de dónde no ir.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

RUTA_MEMORIA = Path(__file__).parent.parent / "memoria"
RUTA_EPISODIOS = RUTA_MEMORIA / "episodios_N1.jsonl"
RUTA_LECCIONES = RUTA_MEMORIA / "lecciones_N2.jsonl"

FALLOS = ("trampa", "reflejo", "error", "agotado", "colgado", "atascado")


def guardar_episodio(tipo: str, resumen: str, resultado: str, detalle: str = "",
                     firma: str = None):
    RUTA_MEMORIA.mkdir(exist_ok=True)
    episodio = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "tipo": tipo,            # "intento" | "reflexion" | "validacion" | "ejecucion_rapida"
        "resumen": resumen,
        "resultado": resultado,  # "exito" | "trampa" | "reflejo" | "error" | "agotado"
        "detalle": detalle,
        "firma": firma,          # mundo donde pasó (v0.4: lecciones por mundo)
    }
    with RUTA_EPISODIOS.open("a", encoding="utf-8") as f:
        f.write(json.dumps(episodio, ensure_ascii=False) + "\n")


def leer_episodios():
    if not RUTA_EPISODIOS.exists():
        return []
    return [json.loads(l) for l in
            RUTA_EPISODIOS.read_text(encoding="utf-8").splitlines() if l.strip()]


def fallos_recientes(n=5):
    """Lo último que salió mal, con su porqué (historia cruda, N1)."""
    fallos = [e for e in leer_episodios() if e["resultado"] in FALLOS]
    return fallos[-n:]


def contar_fallos_hoy():
    """Fallos de HOY (los errores de ayer no cuentan para la dopamina:
    cada día se mide contra sí mismo)."""
    hoy = datetime.now(timezone.utc).date().isoformat()
    return len([e for e in leer_episodios()
                if e["tipo"] == "intento" and e["resultado"] in FALLOS
                and e.get("ts", "").startswith(hoy)])


# ---------------------------------------------------------------------------
# N2 — lecciones destiladas en el sueño (v0.3). El temario del planificador.
# ---------------------------------------------------------------------------
def episodios_para_sonar():
    """Fallos aún no destilados por el Lector Ajeno."""
    return [e for e in leer_episodios()
            if e["resultado"] in FALLOS and not e.get("soñado")]


def marcar_sonados():
    """Los fallos destilados pasan a 'soñados': quedan en N1 como historia
    auditable, pero ya no se sirven crudos al consejo."""
    datos = []
    for e in leer_episodios():
        if e["resultado"] in FALLOS:
            e["soñado"] = True
        datos.append(e)
    RUTA_MEMORIA.mkdir(exist_ok=True)
    with RUTA_EPISODIOS.open("w", encoding="utf-8") as f:
        for e in datos:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")


def guardar_leccion(texto: str, origen: str = "", firma: str = None) -> bool:
    """Añade una lección a N2. Devuelve False si ya existía (dedupe).
    firma = mundo de origen: las lecciones solo se sirven a su mundo
    (una lección de la rejilla no le sirve a archivos y viceversa)."""
    texto = texto.strip()
    if not texto:
        return False
    RUTA_MEMORIA.mkdir(exist_ok=True)
    if any(l["leccion"] == texto for l in leer_lecciones()):
        return False
    leccion = {"ts": datetime.now(timezone.utc).isoformat(),
               "leccion": texto, "origen": origen, "firma": firma}
    with RUTA_LECCIONES.open("a", encoding="utf-8") as f:
        f.write(json.dumps(leccion, ensure_ascii=False) + "\n")
    return True


def leer_lecciones():
    if not RUTA_LECCIONES.exists():
        return []
    return [json.loads(l) for l in
            RUTA_LECCIONES.read_text(encoding="utf-8").splitlines() if l.strip()]


def temario(n_crudos=5, n_lecciones=5, firma: str = None):
    """Lo que el planificador estudia: lecciones destiladas del sueño (N2)
    PRIMERO, y fallos crudos aún no soñados DESPUÉS. Filtrado por firma:
    cada mundo bebe solo de sus propias lecciones y fallos (las entradas
    sin firma son de antes de v0.4: legado, se sirven a todos)."""
    lecciones = [{"resumen": "lección del sueño (Lector Ajeno)",
                  "resultado": "leccion", "detalle": l["leccion"]}
                 for l in leer_lecciones()
                 if firma is None or l.get("firma") in (None, firma)]
    lecciones = lecciones[-n_lecciones:]
    crudos = [dict(e) for e in episodios_para_sonar()
              if firma is None or e.get("firma") in (None, firma)]
    crudos = crudos[-n_crudos:]
    return lecciones + crudos
