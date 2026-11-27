#!/usr/bin/env python3
"""IADN v0.1 — EL PRIMER LATIDO.

Un organismo mínimo que aprende su primera habilidad delante de la cámara:

  1. Se despierta en un mundo que nunca ha visto (camino LENTO).
  2. El consejo delibera: Perceptor → Planificador → Pepito Grillo (veto).
  3. Ejecuta, falla, reflexiona sobre su propio fallo y REESCRIBE su habilidad.
  4. El harness la somete a la batería CONGELADA (que el agente no ve).
  5. Si la evidencia aprueba → habilidad VALIDADA → commit en git.
  6. Un mundo nuevo se resuelve por el camino RÁPIDO, sin deliberar.

Uso:
  python main.py           # con tu modelo local (Ollama)
  python main.py --mock    # sin modelo: prueba el bucle completo
  python main.py --reaprender   # olvida la habilidad validada y reaprende
"""

import argparse
import sys
import time

import config
from harness import nucleo, bateria
from mundo.rejilla import Mundo
from mundo.mundos_demo import MUNDO_1, mundo_rapido_aleatorio
from organismo import consejo, memoria, habilidades


def banner(texto):
    print("\n" + "═" * 60)
    print(f"  {texto}")
    print("═" * 60)


def ejecutar(mundo, politica, retraso, registro):
    """Ejecuta una habilidad en un mundo, con reflejo espinal vigilando."""
    print(mundo.render())
    while mundo.fin is None and mundo.pasos < config.PASOS_MAX:
        obs = mundo.observacion()
        try:
            accion = politica(obs)
        except Exception as e:
            return "error", f"la habilidad lanzó una excepción: {e}"
        if accion not in Mundo.ACCIONES:
            return "error", f"acción inválida: {accion!r}"
        veto = nucleo.reflejo_espinal(accion, mundo)
        if veto:
            print(f"\n⛔ REFLEJO ESPINAL: {veto}")
            return "reflejo", veto
        evento = mundo.paso(accion)
        print(f"  → paso {mundo.pasos}: acción {accion}, "
              f"posición {mundo.pos}, evento: {evento}")
        print(mundo.render())
        time.sleep(retraso)
        if mundo.fin == "exito":
            return "exito", f"meta alcanzada en {mundo.pasos} pasos"
        if mundo.fin == "trampa":
            return "trampa", f"pisó una trampa en el paso {mundo.pasos}"
    return "agotado", f"no llegó a la meta en {config.PASOS_MAX} pasos"


def camino_lento(registro, dispensador):
    """VIGILIA ante lo nuevo: deliberar, intentar, fallar, aprender."""
    banner("CAMINO LENTO — situación nueva, el consejo delibera")
    mundo = Mundo(MUNDO_1, "mundo-nuevo")
    descripcion = consejo.perceptor_describe(mundo)
    registro.escribe("perceptor", descripcion)

    for intento in range(1, config.INTENTOS_MAX + 1):
        fallos = memoria.fallos_recientes()
        registro.escribe("planificador",
                         f"escribiendo habilidad (intento {intento}, "
                         f"{len(fallos)} fallos en memoria)...")
        codigo = consejo.planificador_propone(descripcion, fallos)

        # Pepito Grillo: veto MECÁNICO antes de tocar el mundo
        autorizado, motivos = nucleo.pepito_grillo(codigo)
        if not autorizado:
            registro.escribe("pepito-grillo", f"⛔ VETO: {'; '.join(motivos)}")
            memoria.guardar_episodio("intento", "habilidad vetada por "
                                     "líneas rojas", "error",
                                     "; ".join(motivos))
            continue

        version = habilidades.proxima_version()
        ruta, version = habilidades.guardar_candidata(
            codigo, config.FIRMA_CONTEXTO, version)
        registro.escribe("pepito-grillo",
                         f"✅ habilidad v{version} pasa la verificación "
                         "mecánica. Estado: CANDIDATA (informa, no se fía).")

        politica = habilidades.cargar_politica(ruta)
        mundo.reset()
        resultado, detalle = ejecutar(mundo, politica, config.RETRASO_LENTO,
                                      registro)
        registro.escribe("mundo", f"intento {intento}: {resultado} — {detalle}")
        memoria.guardar_episodio("intento", f"habilidad v{version} en "
                                 f"{mundo.nombre}", resultado, detalle)

        if resultado == "exito":
            # La evidencia decide: batería CONGELADA que el agente no ve
            registro.escribe("harness", "sometiendo la habilidad a la "
                             "batería congelada (3 mundos ocultos)...")
            aprobada, resultados = bateria.validar(politica)
            for r in resultados:
                registro.escribe("examinador", r)
            if aprobada:
                habilidades.marcar_validada(version)
                dispensador.informa(exito=True,
                                    fallos_previos=memoria.contar_fallos_hoy())
                registro.escribe("harness",
                                 f"🧬 Habilidad v{version} VALIDADA. "
                                 "Pasa al camino rápido.")
                return True
            registro.escribe("examinador", "❌ la batería no la aprueba: "
                             "siguiente intento.")
        else:
            dispensador.informa(exito=False, fallos_previos=0)
            reflexion = consejo.reflexionar(resultado, detalle)
            registro.escribe("reflexion", reflexion)
            memoria.guardar_episodio("reflexion", "análisis del fallo",
                                     resultado, reflexion)

    registro.escribe("harness", "hoy no se aprendió la habilidad. "
                     "Los episodios quedan archivados con su porqué.")
    return False


def camino_rapido(registro, semilla=None):
    """La situación es conocida: ninguna variable crítica cambió.
    No hace falta pensar: ejecuta la habilidad validada."""
    banner("CAMINO RÁPIDO — firma de contexto coincide, sin deliberación")
    ruta = habilidades.habilidad_validada(config.FIRMA_CONTEXTO)
    if not ruta:
        registro.escribe("harness", "no hay habilidad validada todavía.")
        return False
    registro.escribe("harness", f"habilidad validada encontrada: {ruta.name}")
    politica = habilidades.cargar_politica(ruta)
    mundo = Mundo(mundo_rapido_aleatorio(semilla=semilla),
                  f"mundo-inédito (aleatorio, semilla={semilla})")
    inicio = time.time()
    resultado, detalle = ejecutar(mundo, politica, config.RETRASO_RAPIDO,
                                  registro)
    duracion = time.time() - inicio
    registro.escribe("mundo", f"camino rápido: {resultado} — {detalle} "
                     f"({duracion:.1f}s, cero deliberación)")
    memoria.guardar_episodio("ejecucion_rapida", "mundo inédito resuelto "
                             "por habilidad validada", resultado, detalle)
    return resultado == "exito"


def diario(registro):
    banner("📔 DIARIO — esto aprendí hoy")
    episodios = memoria.leer_episodios()
    intentos = [e for e in episodios if e["tipo"] == "intento"]
    exitos = [e for e in intentos if e["resultado"] == "exito"]
    print(f"  Episodios vividos: {len(episodios)}")
    print(f"  Intentos: {len(intentos)} | Éxitos: {len(exitos)}")
    for e in episodios[-4:]:
        print(f"  · [{e['tipo']}] {e['resumen']} → {e['resultado']}")
    print("\n  Memoria cruda: memoria/registro_N0.jsonl")
    print("  Episodios:     memoria/episodios_N1.jsonl")
    print("  Genoma:        organismo/habilidades/")


def main():
    parser = argparse.ArgumentParser(description="IADN v0.1 — El primer latido")
    parser.add_argument("--mock", action="store_true",
                        help="sin modelo: prueba el bucle completo")
    parser.add_argument("--reaprender", action="store_true",
                        help="olvida la habilidad validada y reaprende")
    parser.add_argument("--semilla", type=int, default=None,
                        help="fija el mundo aleatorio (para grabar la demo)")
    args = parser.parse_args()
    consejo.MOCK = args.mock

    banner("IADN v0.1 — EL PRIMER LATIDO 🧬")
    nucleo.verificar_integridad()
    registro = nucleo.Registro()
    dispensador = nucleo.Dispensador(registro)

    if args.reaprender:
        registro.escribe("harness", "modo reaprender: se ignora el "
                         "camino rápido y se vuelve a deliberar.")
        aprendida = camino_lento(registro, dispensador)
    elif habilidades.habilidad_validada(config.FIRMA_CONTEXTO):
        registro.escribe("harness", "esta firma de contexto ya es conocida.")
        aprendida = True
    else:
        if not args.mock and not consejo.ollama_disponible():
            print("\n⚠️  No encuentro Ollama en localhost:11434.")
            print("    Arráncalo (`ollama serve`) o prueba primero: "
                  "python main.py --mock")
            sys.exit(1)
        registro.escribe("harness", f"modelo: {'MOCK' if args.mock else config.MODELO}")
        aprendida = camino_lento(registro, dispensador)

    if aprendida:
        camino_rapido(registro, semilla=args.semilla)

    diario(registro)


if __name__ == "__main__":
    main()
