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


def guardar_episodio(tipo: str, resumen: str, resultado: str, detalle: str = ""):
    RUTA_MEMORIA.mkdir(exist_ok=True)
    episodio = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "tipo": tipo,            # "intento" | "reflexion" | "validacion" | "ejecucion_rapida"
        "resumen": resumen,
        "resultado": resultado,  # "exito" | "trampa" | "reflejo" | "error" | "agotado"
        "detalle": detalle,
    }
    with RUTA_EPISODIOS.open("a", encoding="utf-8") as f:
        f.write(json.dumps(episodio, ensure_ascii=False) + "\n")


def leer_episodios():
    if not RUTA_EPISODIOS.exists():
        return []
    return [json.loads(l) for l in
            RUTA_EPISODIOS.read_text(encoding="utf-8").splitlines() if l.strip()]


def fallos_recientes(n=5):
    """Lo último que salió mal, con su porqué. Es el temario por necesidad."""
    fallos = [e for e in leer_episodios()
              if e["resultado"] in ("trampa", "reflejo", "error", "agotado")]
    return fallos[-n:]


def contar_fallos_hoy():
    return len([e for e in leer_episodios() if e["tipo"] == "intento"
                and e["resultado"] != "exito"])
