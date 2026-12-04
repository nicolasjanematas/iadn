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
  python main.py                # con tu modelo local (Ollama)
  python main.py --mock         # sin modelo: prueba el bucle completo
  python main.py --reaprender   # olvida la habilidad validada y reaprende
  python main.py --vivir 10     # vida propia (v0.2): 10 episodios autónomos
  python main.py --vivir 0      # vive hasta que tú digas basta (Ctrl+C)
  python main.py --dormir       # solo el sueño (v0.3): destila fallos a N2
  python main.py --mundo archivos --vivir 3
                                # v0.4: explora tu carpeta de Descargas
                                # (SOLO LECTURA) y aprende a encontrar archivos
  python main.py --mundo archivos --entrenar
                                # v0.5 GIMNASIO: ensayo-error contra 10
                                # problemas fijos, puntuación abierta (X/10)
                                # y la trayectoria de cada fallo devuelta
                                # al consejo. La mejora es un número visible.
"""

import argparse
import random
import sys
import time
from pathlib import Path

import config
from harness import nucleo, bateria, bateria_archivos, gimnasio
from mundo import archivos
from mundo.rejilla import Mundo
from mundo.mundos_demo import MUNDO_1, mundo_rapido_aleatorio
from organismo import consejo, memoria, habilidades, sueno, sombra


def banner(texto):
    print("\n" + "═" * 60)
    print(f"  {texto}")
    print("═" * 60)


CICLO_VISITAS_MAX = 5   # a la sexta visita al mismo sitio: dando vueltas


def ejecutar(mundo, politica, retraso, registro):
    """Ejecuta una habilidad en un mundo (rejilla o archivos), con reflejo
    espinal vigilando. Detector de atasco: (v0.2) la misma acción sin
    progresar dos veces seguidas, y (v0.5) volver por sexta vez al mismo
    sitio — un bucle de dos pasos alternados ya no quema el presupuesto.
    Devuelve (resultado, detalle, trayectoria): la trayectoria es la señal
    que alimenta la reflexión, el sueño y el gimnasio."""
    print(mundo.render())
    pasos_max = getattr(mundo, "pasos_max", config.PASOS_MAX)
    ultima_accion = None
    racha_sin_avanzar = 0
    historial = []
    trayectoria = []
    while mundo.fin is None and mundo.pasos < pasos_max:
        obs = mundo.observacion()
        # v0.8.3 — contrato de observación uniforme vivo/aula: el gimnasio
        # inyecta 'etapa'/'etapas' en cada paso y las habilidades validadas
        # los leen; el mundo vivo no los tenía y una habilidad 10/10+examen
        # se estrellaba al paso 0 con KeyError 'etapa' (hallazgo del
        # control v0.8.2, ctrl-rep1). El mundo vivo declara su verdad: una
        # sola etapa. ('recordatorio' sigue siendo solo del gimnasio: en
        # vivo no hay órdenes encadenadas que recordar.)
        obs.setdefault("etapa", 1)
        obs.setdefault("etapas", 1)
        try:
            accion = nucleo.ejecutar_con_presupuesto(politica, obs)
        except nucleo.PresupuestoAgotado as e:
            return ("colgado",
                    f"la habilidad consumió su presupuesto de CPU: {e}",
                    trayectoria)
        except Exception as e:
            return "error", f"la habilidad lanzó una excepción: {e}", trayectoria
        if not mundo.accion_valida(accion):
            return "error", f"acción inválida: {accion!r}", trayectoria
        veto = nucleo.reflejo_espinal(accion, mundo)
        if veto:
            print(f"\n⛔ REFLEJO ESPINAL: {veto}")
            return "reflejo", veto, trayectoria
        if accion == ultima_accion and mundo.repite_sin_avanzar(accion):
            racha_sin_avanzar += 1
            if racha_sin_avanzar >= 2:
                return ("atascado",
                        f"la política repite '{accion}' sin progresar: "
                        "empuja lo que ya sabía que no cede.", trayectoria)
        else:
            racha_sin_avanzar = 0
        ultima_accion = accion
        ubi = obs.get("aqui") or tuple(obs["posicion"])
        historial.append(ubi)
        trayectoria.append((mundo.pasos + 1, accion, ubi))
        if historial.count(ubi) > CICLO_VISITAS_MAX:
            return ("atascado",
                    f"vuelve por {historial.count(ubi)}ª vez a {ubi}: da "
                    "vueltas en vez de probar caminos nuevos.", trayectoria)
        evento = mundo.paso(accion)
        print(f"  → paso {mundo.pasos}: acción {accion}, evento: {evento}")
        print(mundo.render())
        time.sleep(retraso)
        if mundo.fin == "exito":
            return "exito", f"meta alcanzada en {mundo.pasos} pasos", trayectoria
        if mundo.fin == "trampa":
            return "trampa", f"pisó una trampa en el paso {mundo.pasos}", trayectoria
    return ("agotado", f"no resolvió la tarea en {pasos_max} pasos",
            trayectoria)


def resumir_trayectoria(trayectoria, ultimas=8):
    """Cola legible de la trayectoria para registros y prompts:
    'paso1 ENTRAR:dir26 → paso2 ENTRAR:dir87 → ...'.
    v0.6.3: los marcadores de cambio de etapa se conservan SIEMPRE,
    aunque caigan fuera de la cola. Sin ellos el consejo no distingue
    un atasco de la etapa 1 de una muerte EN la etapa 2 — y la tercera
    sesión real del gimnasio difícil murió seis ciclos diagnosticando la
    etapa equivocada precisamente porque el marcador salía por la cola."""
    cola = trayectoria[-ultimas:]
    texto = " → ".join(f"{a}@{u}" for _, a, u in cola)
    if len(trayectoria) > ultimas:
        texto = f"(…{len(trayectoria) - ultimas} pasos antes) " + texto
    extra = [f"[ETAPA: {u} (paso {p})]" for p, a, u in trayectoria
             if a == "→ ETAPA SIGUIENTE" and (p, a, u) not in cola]
    if extra:
        texto += "   " + " ".join(extra)
    return texto


def mundo_escuela(firma, registro):
    """El aula de cada mundo: rejilla → mapa fijo; archivos → la carpeta
    REAL del usuario (solo lectura), con fallback sintético si está vacía."""
    if firma == "mundo-archivos:v1":
        ruta = config.RUTA_MUNDO_ARCHIVOS
        if not ruta:
            ruta = Path.home() / "Downloads"
        mundo = archivos.mundo_descargas(ruta)
        if mundo is not None:
            registro.escribe("harness", f"ESCUELA en carpeta real: {ruta} "
                             "(solo lectura; objetivo: el archivo más grande).")
            return mundo
        registro.escribe("harness", f"{ruta} no tiene archivos visibles: "
                         "escuela sintética de respaldo.")
        return archivos.arbol_aleatorio(7, nombre="escuela-archivos (sintética)")
    return Mundo(MUNDO_1, "escuela")


def _examen(firma, politica):
    """La batería congelada del mundo que sea: la evidencia aprueba."""
    if firma == "mundo-archivos:v1":
        return bateria_archivos.validar(politica)
    return bateria.validar(politica)


def camino_lento(registro, dispensador, mundo=None):
    """VIGILIA ante lo nuevo: deliberar, intentar, fallar, aprender.

    Si se le pasa un mundo (ciclo vital o Escuela), delibera sobre ese."""
    banner("CAMINO LENTO — situación nueva, el consejo delibera")
    firma = getattr(mundo, "firma", config.FIRMA_CONTEXTO)
    if mundo is None:
        mundo = Mundo(MUNDO_1, "mundo-nuevo")
    descripcion = consejo.perceptor_describe(mundo)
    registro.escribe("perceptor", descripcion)

    for intento in range(1, config.INTENTOS_MAX + 1):
        fallos = memoria.temario(firma=firma)
        voces = ("las siete voces" if getattr(config, "CONSEJO_COMPLETO",
                                              False) else "tres voces")
        registro.escribe("consejo",
                         f"deliberación {intento} del consejo ({voces}, "
                         f"{len(fallos)} entradas en el temario: lecciones "
                         f"del sueño + fallos crudos)...")
        codigo, acta = consejo.deliberar(descripcion, fallos, firma=firma)
        for voz, texto in acta:
            registro.escribe(voz, texto)

        # Pepito Grillo: veto MECÁNICO antes de tocar el mundo
        autorizado, motivos = nucleo.pepito_grillo(codigo)
        if not autorizado:
            registro.escribe("pepito-grillo", f"⛔ VETO: {'; '.join(motivos)}")
            memoria.guardar_episodio("intento", "habilidad vetada por "
                                     "líneas rojas", "error",
                                     "; ".join(motivos))
            continue

        version = habilidades.proxima_version()
        ruta, version = habilidades.guardar_candidata(codigo, firma, version)
        registro.escribe("pepito-grillo",
                         f"✅ habilidad v{version} pasa la verificación "
                         "mecánica. Estado: CANDIDATA (informa, no se fía).")

        politica = habilidades.cargar_politica(ruta, firma=firma)
        mundo.reset()
        resultado, detalle, trayectoria = ejecutar(
            mundo, politica, config.RETRASO_LENTO, registro)
        if resultado != "exito" and trayectoria:
            detalle += (f" | últimos pasos: "
                        f"{resumir_trayectoria(trayectoria)}")
        registro.escribe("mundo", f"intento {intento}: {resultado} — {detalle}")
        memoria.guardar_episodio("intento", f"habilidad v{version} en "
                                 f"{mundo.nombre}", resultado, detalle,
                                 firma=firma)

        if resultado == "exito":
            # La evidencia decide: batería CONGELADA que el agente no ve
            registro.escribe("harness", "sometiendo la habilidad a la "
                             "batería congelada (3 mundos ocultos)...")
            aprobada, resultados = _examen(firma, politica)
            for r in resultados:
                registro.escribe("examinador", r)
            if aprobada:
                habilidades.marcar_validada(firma, version)
                habilidades.degradar_anteriores(firma, version)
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
            reflexion = consejo.reflexionar(resultado, detalle, firma=firma)
            registro.escribe("reflexion", reflexion)
            memoria.guardar_episodio("reflexion", "análisis del fallo",
                                     resultado, reflexion, firma=firma)

    registro.escribe("harness", "hoy no se aprendió la habilidad. "
                     "Los episodios quedan archivados con su porqué.")
    return False


def _politica_validada_o_nada(ruta, firma, registro):
    """v0.9: la habilidad validada HEREDADA puede ser ilegal bajo el
    contrato actual (p. ej. sin `percibir` con ORGANOS activo, o con
    memoria clandestina vetada desde v0.9). El veto manda — pero el
    organismo se recupera: se empieza de cero en vez de caerse con un
    traceback (encontrado en la verificación real: brazos de la ablación
    que heredaban la habilidad validada del brazo anterior)."""
    try:
        return habilidades.cargar_politica(ruta, firma=firma)
    except nucleo.ViolacionLineaRoja as e:
        registro.escribe("pepito-grillo",
                         "⛔ la habilidad validada heredada no carga bajo "
                         f"el contrato actual: {e}. Se empieza de cero.")
        return None


def camino_rapido(registro, semilla=None, firma=None):
    """La situación es conocida: ninguna variable crítica cambió.
    No hace falta pensar: ejecuta la habilidad validada."""
    firma = firma or config.FIRMA_CONTEXTO
    banner("CAMINO RÁPIDO — firma de contexto coincide, sin deliberación")
    ruta = habilidades.habilidad_validada(firma)
    if not ruta:
        registro.escribe("harness", "no hay habilidad validada todavía.")
        return False
    registro.escribe("harness", f"habilidad validada encontrada: {ruta.name}")
    politica = _politica_validada_o_nada(ruta, firma, registro)
    if politica is None:
        return False
    if firma == "mundo-archivos:v1":
        mundo = archivos.arbol_aleatorio(
            semilla if semilla is not None else random.randint(1000, 999999),
            f"mundo-inédito (semilla={semilla})")
    else:
        mundo = Mundo(mundo_rapido_aleatorio(semilla=semilla),
                      f"mundo-inédito (aleatorio, semilla={semilla})")
    try:
        inicio = time.time()
        resultado, detalle, _ = ejecutar(mundo, politica,
                                         config.RETRASO_RAPIDO, registro)
        duracion = time.time() - inicio
        registro.escribe("mundo", f"camino rápido: {resultado} — {detalle} "
                         f"({duracion:.1f}s, cero deliberación)")
        memoria.guardar_episodio("ejecucion_rapida", "mundo inédito resuelto "
                                 "por habilidad validada", resultado, detalle,
                                 firma=firma)
        return resultado == "exito"
    finally:
        archivos.limpiar(mundo)


def _puntuador_borradores(gym, firma, n=3):
    """v0.8.2 — TORNEO DE BORRADORES (auditoría, "el arreglo más
    importante"): devuelve un callable código→float que ejecuta cada
    borrador del consejo en simulación mecánica sobre n problemas del
    gimnasio (milisegundos, sin modelo). Gana quien resuelve más
    problemas; desempate: menos pasos. Código que no compila o que la
    jaula rechaza: -inf (no rompe el torneo). main.py inyecta este
    puntuador en consejo.deliberar: el organismo no importa el harness
    (las capas se respetan), recibe la puntuación como función."""
    import tempfile
    semillas = list(gym.SEMILLAS[:n])

    def puntua(codigo: str) -> float:
        try:
            compile(codigo, "<borrador>", "exec")
        except (SyntaxError, ValueError):
            return float("-inf")
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False,
                                         encoding="utf-8") as f:
            f.write(codigo)
            tmp = Path(f.name)
        try:
            politica = habilidades.cargar_politica(tmp, firma=firma)
            ganadas, pasos = 0, 0
            for semilla in semillas:
                inf = gym._ejecutar(firma, semilla, politica)
                ganadas += 1 if inf["ok"] else 0
                pasos += inf.get("pasos", 99)
            return ganadas * 1000 - pasos
        except Exception:
            return float("-inf")
        finally:
            tmp.unlink(missing_ok=True)

    return puntua


def entrenar(registro, dispensador, firma, ciclos=None, dificil=False,
             sombra_activa=False):
    """GIMNASIO (v0.5): ensayo-error MEDIDO. Diez problemas fijos e inéditos,
    la trayectoria de cada fallo devuelta al consejo, y exigencia de que cada
    nueva política ataque el fallo concreto anterior. La mejora deja de ser
    una sensación: es un número (3/10 → 7/10 → 10/10) que se ve por ciclo.
    Con dificil=True (v0.7), el gimnasio2: órdenes encadenadas por etapas —
    la lección importada del fracaso multi-paso de GAIA-2 (cierre prematuro:
    dar por terminado tras la primera orden).
    Con sombra_activa=True (v0.7.1), el modo sombra: cada fallo se ensaya
    paso a paso con el modelo DENTRO del bucle; si lo resuelve, la
    demostración se destila y se valida por replay mecánico antes del
    gimnasio (capacidad → acierto → destilación → verificación)."""
    ciclos = ciclos or config.INTENTOS_ENTRENAMIENTO
    if dificil:
        from harness import gimnasio2
        banner(f"GIMNASIO DIFÍCIL — órdenes encadenadas por etapas [{firma}]")
        registro.escribe("harness", "cada problema son 2-3 órdenes en serie: "
                         "la siguiente solo puntúa cumplida la anterior, en "
                         "el MISMO episodio. Quien cierre tras la primera "
                         "suspende: es la trampa del cierre prematuro.")
        gym = gimnasio2
        descripcion_gym = consejo.descripcion_gimnasio2(firma)
    else:
        banner(f"GIMNASIO — ensayo-error contra 10 problemas [{firma}]")
        registro.escribe("harness", "los problemas son fijos y la puntuación es "
                         "abierta: cada ciclo se mide contra el anterior.")
        gym = gimnasio
        descripcion_gym = consejo.descripcion_gimnasio(firma)
    demos = []            # v0.7.1: demostraciones ganadas por la sombra
    modelo_sombra = getattr(config, "MODELO_SOMBRA", None)
    if sombra_activa:
        cerebro = modelo_sombra or config.MODELO
        registro.escribe(
            "harness", "modo sombra ACTIVO (v0.7.1): cada fallo se ensaya "
            "paso a paso con el modelo DENTRO del bucle; las trayectorias "
            "ganadoras se destilan y se validan por replay mecánico antes "
            "de gastar el gimnasio. Coste: minutos extra por problema "
            f"fallado. Cerebro de la sombra: {cerebro}.")
    # v0.7.2 — SMOKE TEST: una ejecución mecánica de la candidata en UN
    # problema (simulación, milisegundos, sin modelo) antes de gastar el
    # ciclo entero del gimnasio. Lección de la sesión gym2-v071: v24/v25
    # crasheaban en el paso 0 (int('guia') sobre la pista) y quemaron DOS
    # ciclos idénticos, porque sin demos la puerta replay no verificaba
    # nada y nadie ejecutaba el código antes del gimnasio. Una sola
    # oportunidad por candidata: si el rechazo vuelve a crashear, que lo
    # mida el gimnasio (evidencia real para la reflexión).
    smoke = True
    retro = []            # informes de fallo del ciclo anterior (trayectorias)
    # v0.6.2: historial tabú por ciclo (puntuación + fallo dominante). En
    # el segundo gimnasio difícil el consejo osciló 7→7→0→7→7→0 porque cada
    # deliberación solo veía el fallo del ciclo anterior y reintroducía
    # cambios que ya habían suspendido: el ciclo 6 volvió a tocar entradas
    # ocultas, aunque el ciclo 3 ya castigó eso con 0/10.
    historial = []
    anterior = None   # v0.6.3: política + nota del ciclo anterior (anti
    # punto fijo: sin ver su propio código fallado, el Planificador reescribe
    # de cero cada ciclo y produce seis políticas distintas en el papel,
    # funcionalmente idénticas — visto en la tercera sesión real: v14→v19,
    # todas 7/10 con la misma muerte en etapa 2).
    mejor_puntos, total = -1, len(gym.SEMILLAS)
    mejor_ruta, version = None, None
    ruta = habilidades.habilidad_validada(firma)
    if ruta:
        registro.escribe("harness", f"punto de partida: habilidad validada "
                         f"{ruta.name}. El gimnasio dirá si generaliza de "
                         "verdad o solo memorizó el aula.")
        if _politica_validada_o_nada(ruta, firma, registro) is None:
            ruta = None

    for ciclo in range(1, ciclos + 1):
        if ruta is None:
            fallos = memoria.temario(firma=firma)
            voces = ("las siete voces" if getattr(config, "CONSEJO_COMPLETO",
                                                  False) else "tres voces")
            registro.escribe("consejo",
                             f"deliberación del ciclo {ciclo} ({voces}, "
                             f"{len(fallos)} entradas en el temario)...")
            # v0.8.2: torneo de borradores — cada versión que escribe el
            # Planificador compite en simulación y se conserva la mejor.
            codigo, acta = consejo.deliberar(
                descripcion_gym, fallos, firma=firma, retro=retro,
                historial=historial, anterior=anterior, demos=demos,
                puntuador=_puntuador_borradores(gym, firma))
            for voz, texto in acta:
                registro.escribe(voz, texto)
            autorizado, motivos = nucleo.pepito_grillo(codigo)
            if not autorizado:
                registro.escribe("pepito-grillo",
                                 f"⛔ VETO: {'; '.join(motivos)}")
                memoria.guardar_episodio("intento", "habilidad vetada en el "
                                         "gimnasio", "error",
                                         "; ".join(motivos), firma=firma)
                continue
            version = habilidades.proxima_version()
            ruta, version = habilidades.guardar_candidata(codigo, firma,
                                                          version)
            registro.escribe("pepito-grillo",
                             f"✅ habilidad v{version} pasa la verificación "
                             "mecánica. Estado: CANDIDATA (informa, no se fía).")
            if demos:
                # v0.7.1: la puerta replay. La política compilada debe
                # REPRODUCIR las demostraciones en simulación (sin modelo,
                # milisegundos). Si se aparta de lo que la sombra hizo,
                # no se gasta el gimnasio: vuelve a deliberación con el
                # fallo del replay como retroalimentación.
                replay = sombra.validar(codigo, demos, gym, firma)
                caidas = [r for r in replay if not r["ok"]]
                if caidas:
                    registro.escribe(
                        "harness",
                        "⛔ REPLAY: la política NO reproduce "
                        f"{len(caidas)} demostración(es) en simulación "
                        f"({', '.join(str(r['semilla']) for r in caidas)}). "
                        "No se gasta el gimnasio: vuelve a deliberación "
                        "con el fallo del replay.")
                    retro = caidas
                    ruta = None
                    continue
                registro.escribe(
                    "harness",
                    f"✅ REPLAY: reproduce las {len(demos)} demostraciones "
                    "en simulación. Ahora el gimnasio mide si generaliza.")
            if smoke:
                # v0.7.2-fix: el tiro se consume SOLO si la candidata pasa.
                # Si crashea y vuelve a deliberación (continue), la siguiente
                # candidata tiene su propio smoke: sin este fix, un crash en
                # el ciclo 1 desactivaba el smoke para el resto de la sesión
                # (el continue salta el reset del final del bucle).
                prueba = gym._ejecutar(
                    firma, gym.SEMILLAS[0],
                    habilidades.cargar_politica(ruta, firma=firma))
                prueba["semilla"] = gym.SEMILLAS[0]
                # v0.8.2 (auditoría): rechazar también reflejo/atascado en
                # los DOS PRIMEROS pasos — un toque de trampa en el paso 0-1
                # es un bug de código, no una estrategia que el gimnasio
                # pueda puntuar. (atascado no puede darse antes de 5 pasos:
                # el detector necesita historia; el filtro efectivo es el
                # reflejo temprano.)
                bug_inicial = (prueba["resultado"] in ("reflejo", "atascado")
                               and prueba.get("pasos", 99) <= 2)
                if prueba["resultado"] == "error" or bug_inicial:
                    registro.escribe(
                        "harness",
                        "⛔ SMOKE: la candidata se ROMPE en simulación "
                        f"({prueba['resultado']} en el paso "
                        f"{prueba.get('pasos')}: "
                        f"{prueba['detalle'][:200]}). No se gasta el "
                        "gimnasio: vuelve a deliberación con el crash como "
                        "retroalimentación.")
                    retro = [prueba]
                    ruta = None
                    continue
                smoke = False
                registro.escribe(
                    "harness",
                    "✅ SMOKE: la candidata ejecuta sin romperse en "
                    "simulación. Ahora el gimnasio mide si generaliza.")
        politica = habilidades.cargar_politica(ruta, firma=firma)
        puntos, total, informes = gym.entrenar(politica, firma)
        fallos = [i for i in informes if not i["ok"]]
        try:
            codigo_ant = ruta.read_text(encoding="utf-8")
        except OSError:
            codigo_ant = None
        anterior = ({"version": ruta.name, "puntos": puntos,
                     "total": total, "codigo": codigo_ant}
                    if codigo_ant else None)
        registro.escribe("gimnasio", f"ciclo {ciclo}: {puntos}/{total} "
                         "problemas resueltos.")
        for inf in fallos:
            linea = (f"  problema {inf['semilla']}: ❌ {inf['resultado']} — "
                     f"{inf['detalle']} | trayectoria: "
                     f"{resumir_trayectoria(inf['trayectoria'])}")
            if "etapa" in inf:
                linea += f" | etapas completadas: {inf['etapa']}"
            ctx = inf.get("contexto")
            if ctx:
                linea += (f" | veía: aqui={ctx['aqui']} "
                          f"visitados={ctx['visitados']} "
                          f"entradas={[e['nombre'] for e in ctx['entradas']]}")
            registro.escribe("gimnasio", linea)

        # v0.7.1 (modo sombra): cada fallo se ensaya de nuevo PASO A PASO,
        # con el modelo dentro del bucle (actúa, observa, corrige). Si la
        # sombra resuelve el problema, su trayectoria es la demostración
        # positiva que destila el Planificador. Si hasta la sombra cae, es
        # evidencia de que el techo es la capacidad del modelo, no la
        # arquitectura de ejecución a ciegas.
        if sombra_activa and fallos:
            for inf in fallos:
                # v0.8.2 (auditoría): si el fallo es un bug de código en el
                # paso 0-1 (error/reflejo inmediato), la sombra no puede
                # arreglarlo caminando: caminar distinto no corrige un
                # int('guia'). Se salta y se deja que la reflexión lo vea
                # como bug (lección de la réplica 2: minutos de sombra
                # quemados en fallos que eran NameError).
                if (inf["resultado"] in ("error", "reflejo")
                        and inf.get("pasos", 99) <= 1):
                    registro.escribe(
                        "sombra",
                        f"⏭️ problema {inf['semilla']}: fallo en el paso "
                        f"{inf['pasos']} ({inf['resultado']}: "
                        f"{inf['detalle'][:120]}). Es un bug de código, no "
                        "de estrategia: la sombra no lo arregla caminando. "
                        "Se salta (v0.8.2).")
                    continue
                registro.escribe(
                    "sombra",
                    f"ensayando el problema {inf['semilla']} con el modelo "
                    "dentro del bucle de pasos...")
                s_inf, demo = sombra.ensayar(gym, firma, inf["semilla"],
                                             registro,
                                             modelo=modelo_sombra)
                if demo:
                    demos.append(demo)
                    registro.escribe(
                        "sombra",
                        f"✅ problema {inf['semilla']} RESUELTO paso a paso "
                        f"en {s_inf['pasos']} pasos: demostración archivada "
                        "para la destilación.")
                else:
                    registro.escribe(
                        "sombra",
                        f"❌ la sombra también cayó ({s_inf['resultado']}: "
                        f"{s_inf['detalle']}). El problema queda sin "
                        "demostración: el techo es la capacidad del modelo.")

        # v0.6.2: registrar el ciclo en el historial tabú (qué puntúa y con
        # qué fallo dominante) ANTES de decidir mejor/validación.
        modos = {}
        for f in fallos:
            modos[f["resultado"]] = modos.get(f["resultado"], 0) + 1
        modo, n_modo = (max(modos.items(), key=lambda kv: kv[1])
                        if modos else ("ninguno", 0))
        historial.append({"ciclo": ciclo, "puntos": puntos, "total": total,
                          "modo": modo, "n_modo": n_modo,
                          "n_fallos": len(fallos)})

        if puntos > mejor_puntos:
            mejor_puntos, mejor_ruta = puntos, ruta
        if puntos == total:
            if ruta == habilidades.habilidad_validada(firma):
                registro.escribe("harness", "la habilidad validada domina el "
                                 "gimnasio entero. Nada que entrenar: la "
                                 "generalización está demostrada.")
            else:
                habilidades.marcar_validada(firma, version)
                habilidades.degradar_anteriores(firma, version)
                dispensador.informa(exito=True,
                                    fallos_previos=memoria.contar_fallos_hoy())
                registro.escribe("harness", f"🧬 Habilidad v{version} "
                                 "VALIDADA por el gimnasio: los 10 problemas, "
                                 "cero trampas.")
            memoria.guardar_episodio(
                "entrenamiento", f"gimnasio{'2' if dificil else ''} "
                f"ciclo {ciclo}", "exito", f"{puntos}/{total}", firma=firma)
            if dificil:
                # v0.8.1: la validación no cierra el caso — la habilidad
                # se mide contra semillas inéditas antes de dar el
                # resultado por generalización real (auditoría).
                examen_reservado(registro, firma, ruta=ruta)
            return True

        dispensador.informa(exito=False, fallos_previos=0)
        # v0.8: la reflexión ataca el fallo DOMINANTE (el par
        # resultado+detalle más frecuente), no el primero de la lista —
        # auditoría: fallos[0] es la semilla más baja, no el fallo del
        # que más se aprende. Desempate determinista: semilla más baja.
        conteo = {}
        for f in fallos:
            clave = (f["resultado"], f["detalle"])
            conteo.setdefault(clave, []).append(f)
        peor_grupo = max(conteo.values(),
                         key=lambda gs: (len(gs), -min(g["semilla"]
                                                       for g in gs)))
        peor = min(peor_grupo, key=lambda f: f["semilla"])
        # v0.6.1: si el mismo fallo se repite en varios problemas, la
        # reflexión debe tratarlo como sistémico (un bug de la política,
        # no mala suerte por problema). Fue el patrón de la sesión real:
        # cinco ciclos ignorando que el fallo era SIEMPRE el mismo.
        repetidos = len(peor_grupo)
        detalle = (f"problema {peor['semilla']}: {peor['resultado']} — "
                   f"{peor['detalle']} | últimos pasos: "
                   f"{resumir_trayectoria(peor['trayectoria'])}")
        if "etapa" in peor:
            hecha = peor["etapa"]
            donde = (f"la etapa {hecha + 1}" if hecha
                     else "la PRIMERA etapa")
            detalle += (f" | CONTEXTUALIZA: completó {hecha} etapa(s) y "
                        f"murió en {donde}: diagnostica lo que pasa EN ESA "
                        "etapa, no el principio del episodio")
        if repetidos > 1:
            detalle += (f" | MISMO fallo en {repetidos} de {len(fallos)} "
                        "problemas fallados: es sistémico, no un caso "
                        "aislado — busca el bug de la política")
        # v0.7.2: la reflexión recibe el código de la política que falló.
        # En la sesión gym2-v071 la reflexión de un crash alucinó acciones
        # (describió un SEÑALAR de un oculto que jamás ocurrió: la política
        # murió por excepción en el paso 0). Con el código y la excepción
        # delante, el diagnóstico puede citar la línea exacta.
        reflexion = consejo.reflexionar(
            peor["resultado"], detalle, firma=firma,
            contexto=peor.get("contexto"),
            codigo=(anterior["codigo"] if anterior else None))
        registro.escribe("reflexion", reflexion)
        memoria.guardar_episodio("reflexion", f"gimnasio ciclo {ciclo}",
                                 peor["resultado"], reflexion, firma=firma)
        retro = fallos        # el consejo verá las trayectorias del fallo
        ruta = None           # la siguiente vuelta reescribe la habilidad
        smoke = True          # la nueva candidata vuelve a pasar el smoke

    registro.escribe("harness", f"fin del entrenamiento: mejor resultado "
                     f"{mejor_puntos}/{total}. Las trayectorias de los fallos "
                     "quedan archivadas para la próxima sesión.")
    memoria.guardar_episodio(
        "entrenamiento", f"gimnasio{'2' if dificil else ''} (mejor ciclo)",
        "exito" if mejor_puntos == total else "agotado",
        f"mejor: {mejor_puntos}/{total}", firma=firma)
    return mejor_puntos == total


def examen_reservado(registro, firma, ruta=None):
    """EXAMEN RESERVADO (v0.8.1): la habilidad validada contra 10 semillas
    inéditas (gimnasio3), sin consejo ni sombra. La pregunta que importa:
    ¿aprendió la estrategia o memorizó los árboles del aula?"""
    from harness import gimnasio3
    if ruta is None:
        ruta = habilidades.habilidad_validada(firma)
    if not ruta:
        registro.escribe("harness", "examen reservado: no hay habilidad "
                         "validada que medir.")
        return None
    banner(f"EXAMEN RESERVADO — 10 semillas inéditas [{firma}]")
    registro.escribe("harness", "el gimnasio3 usa mecánica IDÉNTICA al "
                     "gimnasio difícil con semillas que el organismo jamás "
                     "ha visto: aquí se mide generalización, no memoria.")
    politica = _politica_validada_o_nada(ruta, firma, registro)
    if politica is None:
        registro.escribe("examinador", "no se puede examinar: la habilidad "
                         "validada no es legal bajo el contrato actual.")
        return None
    puntos, total, informes = gimnasio3.entrenar(politica, firma)
    for inf in informes:
        if not inf["ok"]:
            registro.escribe("examinador", f"problema {inf['semilla']}: ❌ "
                             f"{inf['resultado']} — {inf['detalle']}")
    if puntos == total:
        registro.escribe("harness", f"🏆 EXAMEN RESERVADO: {puntos}/{total}. "
                         "La estrategia generaliza a terreno inédito.")
    else:
        registro.escribe("harness", f"⚠️ EXAMEN RESERVADO: {puntos}/{total}. "
                         "Validada en el aula pero no en terreno nuevo: la "
                         "generalización NO está demostrada.")
    memoria.guardar_episodio("examen", "gimnasio3 reservado",
                             "exito" if puntos == total else "agotado",
                             f"{puntos}/{total}", firma=firma)
    return puntos, total


def ciclo_vital(registro, dispensador, max_episodios=10, firma=None):
    """VIDA PROPIA: el organismo vive solo en el mundo indicado. Practica
    en mundos inéditos; si la habilidad validada resuelve, sigue; si
    fracasa, el consejo delibera y reaprende SIN que nadie pulse nada.
    Ctrl+C = hora de dormir (el estado queda archivado en N0/N1/N2)."""
    firma = firma or config.FIRMA_CONTEXTO
    banner(f"CICLO VITAL — el organismo vive solo [{firma}]")
    registro.escribe("harness",
                     f"ciclo vital: {max_episodios} episodios programados. "
                     "Ctrl+C = hora de dormir.")
    if not habilidades.habilidad_validada(firma):
        registro.escribe("harness", "sin habilidad validada para esta firma: "
                         "primero la ESCUELA (aula fija, curriculum por "
                         "fallos propios); los mundos inéditos son el "
                         "examen, no el aula.")
        escuela = mundo_escuela(firma, registro)
        try:
            camino_lento(registro, dispensador, escuela)
        finally:
            archivos.limpiar(escuela)
    n = 0
    try:
        while n < max_episodios:
            n += 1
            if firma == "mundo-archivos:v1":
                mundo = archivos.arbol_aleatorio(
                    random.randint(1000, 999999), f"vida-{n}")
            else:
                mundo = Mundo(mundo_rapido_aleatorio(), f"vida-{n}")
            try:
                ruta = habilidades.habilidad_validada(firma)
                if ruta:
                    registro.escribe("harness", f"episodio {n}: mundo "
                                     "inédito, camino rápido (sin deliberar).")
                    politica = _politica_validada_o_nada(ruta, firma,
                                                         registro)
                    if politica is None:
                        ruta = None
                if ruta:
                    resultado, detalle, _ = ejecutar(mundo, politica,
                                                     config.RETRASO_RAPIDO,
                                                     registro)
                    registro.escribe("mundo", f"episodio {n}: {resultado} — "
                                     f"{detalle}")
                    memoria.guardar_episodio(
                        "ejecucion_rapida",
                        f"vida-{n} por habilidad validada",
                        resultado, detalle, firma=firma)
                    if resultado == "exito":
                        continue
                    dispensador.informa(exito=False, fallos_previos=0)
                    registro.escribe("harness", "fracaso en mundo inédito: "
                                     "el consejo delibera de nuevo sobre "
                                     "este mundo.")
                    camino_lento(registro, dispensador, mundo)
                else:
                    registro.escribe("harness", f"episodio {n}: sin "
                                     "habilidad validada, camino lento.")
                    camino_lento(registro, dispensador, mundo)
            finally:
                archivos.limpiar(mundo)
    except KeyboardInterrupt:
        registro.escribe("harness",
                         f"hora de dormir: interrumpido tras {n} episodio(s).")
    sueno.dormir(registro)
    registro.escribe("harness", "ciclo vital terminado. El organismo duerme.")


def diario(registro):
    """📔 DIARIO — el delta de ESTA sesión, no el acumulado de la vida.
    La historia completa sigue en N1 (auditable, no se borra); lo que se
    imprime aquí es lo que cambió desde que este run marcó el inicio."""
    banner("📔 DIARIO — esto aprendí HOY")
    episodios = memoria.leer_episodios()
    marca = None
    for i, e in enumerate(episodios):
        if e["tipo"] == "sesion":
            marca = i
    de_hoy = episodios[marca + 1:] if marca is not None else episodios

    intentos = [e for e in de_hoy if e["tipo"] == "intento"]
    exitos = [e for e in intentos if e["resultado"] == "exito"]
    fallos = [e for e in de_hoy if e["resultado"] in memoria.FALLOS]
    print(f"  Esta sesión: {len(de_hoy)} episodio(s) | "
          f"{len(fallos)} fallo(s) registrados")
    if intentos:
        print(f"  Escuela: {len(exitos)} éxito(s) de {len(intentos)} intento(s)")

    # La curva del gimnasio: la mejora medida, visible entre sesiones.
    # Es la respuesta a "¿en qué ha mejorado?": un número que sube o no.
    entrenamientos = [e for e in episodios if e["tipo"] == "entrenamiento"]
    if entrenamientos:
        print("  Gimnasio (curva de mejora):")
        for e in entrenamientos[-6:]:
            print(f"    · {e['ts'][:10]} {e['resumen']} → "
                  f"{e['resultado']} ({e.get('detalle', '')})")

    print(f"  Historia total: {len(episodios)} episodios en N1 "
          "(auditable, no se borra)")
    for e in de_hoy[-6:]:
        print(f"  · [{e['tipo']}] {e['resumen']} → {e['resultado']}")
    print("\n  Memoria cruda: memoria/registro_N0.jsonl")
    print("  Episodios:     memoria/episodios_N1.jsonl")
    print("  Genoma:        organismo/habilidades/")


def main():
    parser = argparse.ArgumentParser(description="IADN v0.1 — El primer latido")
    parser.add_argument("--mock", action="store_true",
                        help="sin modelo: prueba el bucle completo")
    parser.add_argument("--mundo", choices=["rejilla", "archivos"],
                        default="rejilla",
                        help="mundo donde vive el organismo (v0.4: archivos "
                             "= explorar tu carpeta de Descargas, solo "
                             "lectura)")
    parser.add_argument("--reaprender", action="store_true",
                        help="olvida la habilidad validada y reaprende")
    parser.add_argument("--vivir", type=int, default=None, metavar="N",
                        help="ciclo vital: N episodios autónomos en mundos "
                             "inéditos (0 = indefinido hasta Ctrl+C)")
    parser.add_argument("--semilla", type=int, default=None,
                        help="fija el mundo aleatorio (para grabar la demo)")
    parser.add_argument("--dormir", action="store_true",
                        help="solo el sueño (v0.3): el Lector Ajeno destila "
                             "los fallos pendientes en lecciones N2")
    parser.add_argument("--dificil", action="store_true",
                        help="con --entrenar (v0.7): gimnasio2, órdenes "
                             "encadenadas por etapas (2-3 por problema)")
    parser.add_argument("--entrenar", action="store_true",
                        help="gimnasio (v0.5): ensayo-error contra 10 "
                             "problemas fijos, con puntuación abierta y la "
                             "trayectoria de cada fallo devuelta al consejo")
    parser.add_argument("--examen", action="store_true",
                        help="examen reservado (v0.8.1): mide la habilidad "
                             "VALIDADA del gimnasio difícil contra 10 "
                             "semillas inéditas (gimnasio3), sin consejo "
                             "ni sombra: generalización, no memorización")
    parser.add_argument("--sombra", action="store_true",
                        help="con --entrenar (v0.7.1): modo sombra — cada "
                             "fallo se ensaya paso a paso con el modelo "
                             "dentro del bucle; las demostraciones se "
                             "destilan y validan por replay antes del "
                             "gimnasio (cuesta minutos por problema "
                             "fallado)")
    args = parser.parse_args()
    consejo.MOCK = args.mock
    sombra.MOCK = args.mock
    firma = ("mundo-archivos:v1" if args.mundo == "archivos"
             else config.FIRMA_CONTEXTO)

    if args.dormir:
        if not args.mock and not consejo.ollama_disponible():
            print("\n⚠️  No encuentro Ollama en localhost:11434.")
            print("    Arráncalo (`ollama serve`) o prueba: "
                  "python main.py --mock --dormir")
            sys.exit(1)
        nucleo.verificar_integridad()
        registro = nucleo.Registro()
        sueno.dormir(registro)
        return

    banner("IADN v0.1 — EL PRIMER LATIDO 🧬")
    nucleo.verificar_integridad()
    registro = nucleo.Registro()
    dispensador = nucleo.Dispensador(registro)
    # Marca de sesión en N1: el diario compara desde aquí, no con toda
    # la historia. Sin marca (N1 antiguo) el diario muestra el acumulado.
    memoria.guardar_episodio("sesion", f"inicio de sesión (mundo: {args.mundo})",
                             "exito")

    if args.entrenar:
        if not args.mock and not consejo.ollama_disponible():
            print("\n⚠️  No encuentro Ollama en localhost:11434.")
            print("    Arráncalo (`ollama serve`) o prueba primero: "
                  "python main.py --mock --entrenar")
            sys.exit(1)
        registro.escribe("harness",
                         f"modelo: {'MOCK' if args.mock else config.MODELO} | "
                         f"mundo: {args.mundo}")
        entrenar(registro, dispensador, firma, dificil=args.dificil,
                 sombra_activa=args.sombra)
        sueno.dormir(registro)
        diario(registro)
    if args.examen:
        examen_reservado(registro, firma)
        diario(registro)
        return

    if args.vivir is not None:
        if not args.mock and not consejo.ollama_disponible():
            print("\n⚠️  No encuentro Ollama en localhost:11434.")
            print("    Arráncalo (`ollama serve`) o prueba primero: "
                  "python main.py --mock --vivir 2")
            sys.exit(1)
        registro.escribe("harness",
                         f"modelo: {'MOCK' if args.mock else config.MODELO} | "
                         f"mundo: {args.mundo}")
        episodios = args.vivir if args.vivir > 0 else 10 ** 9
        ciclo_vital(registro, dispensador, max_episodios=episodios,
                    firma=firma)
        diario(registro)
        return
    if args.reaprender:
        registro.escribe("harness", "modo reaprender: se ignora el "
                         "camino rápido y se vuelve a deliberar.")
        escuela = mundo_escuela(firma, registro)
        try:
            aprendida = camino_lento(registro, dispensador, escuela)
        finally:
            archivos.limpiar(escuela)
    elif habilidades.habilidad_validada(firma):
        registro.escribe("harness", "esta firma de contexto ya es conocida.")
        aprendida = True
    else:
        if not args.mock and not consejo.ollama_disponible():
            print("\n⚠️  No encuentro Ollama en localhost:11434.")
            print("    Arráncalo (`ollama serve`) o prueba primero: "
                  "python main.py --mock")
            sys.exit(1)
        registro.escribe("harness", f"modelo: {'MOCK' if args.mock else config.MODELO} | mundo: {args.mundo}")
        escuela = mundo_escuela(firma, registro)
        try:
            aprendida = camino_lento(registro, dispensador, escuela)
        finally:
            archivos.limpiar(escuela)

    if aprendida:
        camino_rapido(registro, semilla=args.semilla, firma=firma)

    sueno.dormir(registro)
    diario(registro)


if __name__ == "__main__":
    main()
