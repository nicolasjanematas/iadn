"""EXPERIMENTO DE CONTROL (v0.7.1) — qwen SOLO en el gimnasio, sin andamiaje.

Por qué existe. La primera sesión con modo sombra (log gym2-v071, curva
7,0,0,7,7,7) dejó un cabo suelto argumental: la sombra cayó 32/32, pero la
sombra llevaba MI briefing (las REGLAS del mundo, lecciones y memoria
reciente inyectadas en cada paso). ¿Y si ese briefing frena al modelo en
vez de ayudarlo? Este experimento cierra esa puerta de escape: el MISMO
mecanismo paso a paso (modelo dentro del bucle, misma observación por
paso, mismo gimnasio congelado, mismo detector de ciclos) con un prompt
mínimo que solo dice cómo se escribe una acción. Nada de reglas del mundo,
nada de lecciones, nada de consejos.

Interpretación:
- Si qwen-solo resuelve problemas que la sombra no resolvió → el briefing
  era parte del freno: revisar las REGLAS de la sombra, no el modelo.
- Si qwen-solo cae igual (o peor) → el techo es la capacidad del modelo,
  confirmado dos veces y con dos prompts distintos. Fin de la discusión.

NO es la sesión 2 de la condición de parada: es el control del experimento.
Uso:
    python experimento_qwen_solo.py                      # los 3 duros
    python experimento_qwen_solo.py --todas              # los 10
    python experimento_qwen_solo.py --estilo desnudo     # prompt pelado
"""

from __future__ import annotations

import argparse

from harness import gimnasio2
from organismo import consejo, sombra

_ESTILOS = ("minimo", "desnudo")


def _gramatica(firma: str) -> str:
    if firma == "mundo-rejilla:v1":
        return "N | S | E | O (una letra)"
    return "ENTRAR:<nombre> | SUBIR | SEÑALAR:<nombre>"


def _prompt_minimal(obs: dict, firma: str, estilo: str) -> str:
    """Prompt deliberadamente pobre: solo la interfaz de acciones y la
    observación. Ni reglas del mundo, ni lecciones, ni historial."""
    if estilo not in _ESTILOS:
        raise ValueError(f"estilo desconocido: {estilo}")
    if estilo == "desnudo":
        return (f"Responde SOLO con una acción de esta lista: "
                f"{_gramatica(firma)}\n\n"
                + sombra._render_obs(obs, firma) + "\n\nAcción:")
    return "\n\n".join([
        "Eres un agente que explora un mundo paso a paso. Cada turno "
        "decides UNA acción; a continuación verás la observación del estado "
        "que resulta. Responde SOLO con la acción exacta, una línea, sin "
        "explicación ni formato.",
        f"Acciones válidas: {_gramatica(firma)}",
        "OBSERVACIÓN:\n" + sombra._render_obs(obs, firma),
        "ACCIÓN (una línea):",
    ])


def ensayo(firma: str, semilla: int, estilo: str,
           log=print) -> dict:
    """Un problema del gimnasio con el modelo decidiendo cada paso, igual
    que la sombra pero con el prompt mínimo. Devuelve el informe del gym."""
    estado = {"n": 0}

    def politica(obs):
        estado["n"] += 1
        try:
            prompt = _prompt_minimal(obs, firma, estilo)
            respuesta = consejo._llamar_modelo(prompt)
            accion = sombra._extraer_accion(respuesta, firma)
        except Exception as exc:  # red caída, etc.: no romper el ensayo
            accion = "SUBIR"
            log(f"  [aviso] paso {estado['n']}: llamada al modelo falló "
                f"({exc}); se usa SUBIR")
        aqui = obs.get("aqui") or str(obs.get("posicion"))
        if estado["n"] == 1 or estado["n"] % 10 == 0:
            log(f"  paso {estado['n']}: {aqui} → {accion}")
        return accion

    informe = gimnasio2._ejecutar(firma, semilla, politica)
    informe["semilla"] = semilla
    return informe


def main() -> None:
    ap = argparse.ArgumentParser(
        description="qwen solo en el gimnasio (control de la sombra)")
    ap.add_argument("--mundo", default="archivos",
                    choices=["archivos", "rejilla"])
    ap.add_argument("--semillas", default="2001,2008,2009",
                    help="lista separada por comas (por defecto los 3 duros)")
    ap.add_argument("--todas", action="store_true",
                    help="los 10 problemas del gimnasio difícil")
    ap.add_argument("--estilo", default="minimo", choices=list(_ESTILOS))
    args = ap.parse_args()

    firma = f"mundo-{args.mundo}:v1"
    semillas = (list(gimnasio2.SEMILLAS) if args.todas else
                [int(s) for s in args.semillas.split(",")])

    print("═" * 60)
    print("  EXPERIMENTO DE CONTROL — qwen SOLO (sin REGLAS ni lecciones)")
    print("═" * 60)
    print(f"  mundo: {args.mundo} | estilo: {args.estilo} | "
          f"problemas: {len(semillas)}")

    ok = 0
    for semilla in semillas:
        print(f"\n[qwen-solo] problema {semilla}...")
        inf = ensayo(firma, semilla, args.estilo)
        if inf["resultado"] == "exito":
            ok += 1
        marca = "✅" if inf["resultado"] == "exito" else "❌"
        detalle = (inf.get("detalle") or "")[:160]
        print(f"[qwen-solo] {marca} {semilla}: {inf['resultado']} "
              f"({inf.get('pasos', '?')} pasos, etapa {inf.get('etapa', 0)})"
              + (f" — {detalle}" if detalle else ""))

    print("\n" + "─" * 60)
    print(f"[qwen-solo] RESULTADO: {ok}/{len(semillas)} con estilo "
          f"'{args.estilo}' (la sombra con briefing completo: 0/32)")
    if ok == 0:
        print("[qwen-solo] Veredicto: el techo es la capacidad del modelo, "
              "con y sin andamiaje.")
    else:
        print("[qwen-solo] Veredicto: el briefing de la sombra frena. "
              "Revisar REGLAS, no el modelo.")


if __name__ == "__main__":
    main()
