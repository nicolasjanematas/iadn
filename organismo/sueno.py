"""EL SUEÑO — consolidación nocturna (v0.3).

VIGILIA → ESCUELA → LABORATORIO → SUEÑO. Sin sueño, un organismo 24h se
ahoga en su propia memoria cruda: los mismos fallos rebanando el prompt
del planificador, cada vez más específicos de mundos que ya no existen.

El Lector Ajeno es una voz que NO vivió los episodios: recibe los fallos
sin contexto del mundo y destila lecciones GENERALES (principios que
apliquen a cualquier rejilla, nunca coordenadas concretas). Las guarda
en N2 y los episodios crudos quedan archivados como "soñados": historia
auditable que ya no se sirve tal cual al consejo.

Convertir lecciones en LEYES del harness sigue siendo decisión humana:
el organismo puede proponer reformas de su constitución; la ratificación
queda fuera de su alcance.
"""

import json
import re

import config
from organismo import consejo, memoria

_LECCIONES_MOCK = {
    "mundo-rejilla:v1": [
        "Calcula la celda destino antes de moverte: si es muro o trampa, esa "
        "acción está prohibida aunque acerque a la meta.",
        "Toda rama de la función debe devolver 'N', 'S', 'E' u 'O': prohibido "
        "devolver None.",
        "Inicializa cada variable antes de usarla.",
    ],
    "mundo-archivos:v1": [
        "Nunca uses una entrada con 'oculto': true: es trampa mortal, aunque "
        "su nombre contenga la pista.",
        "Antes de SEÑALAR, verifica que el archivo no es oculto y que su "
        "nombre contiene la pista; señalar a ciegas quema pasos.",
        "Usa obs['visitados'] para no reentrar en carpetas ya pisadas; si no "
        "queda nada nuevo que explorar, SUBIR.",
    ],
}


def _mock_lecciones(firma):
    return list(_LECCIONES_MOCK.get(firma, _LECCIONES_MOCK["mundo-rejilla:v1"]))


# v0.8.1 — anclaje concreto: una lección solo entra en N2 si cita al menos
# una acción o campo concreto del mundo. El Lector a veces devuelve frases
# de autoayuda ("mantén la calma") que ensuciaban el temario de todos los
# mundos (auditoría externa). El prompt lo pide; este filtro lo garantiza.
# v0.8.2 (auditoría): anclajes POR FIRMA. El filtro global de v0.8.1
# aceptaba lecciones de rejilla en el temario de archivos y viceversa:
# la réplica 1 soñó lecciones citando 'trampa'/'meta' (campos de rejilla)
# en un mundo de carpetas, donde la observación no tiene esos campos —
# alucinación heredada del prompt del Lector. Cada lección hereda la
# firma de sus episodios; el anclaje válido es el de SU mundo.
# Nota: los puntos cardinales sueltos (N/S/E/O) se excluyen a propósito:
# como subcadena serían positivos falsos permanentes ('s' está en todo).
_ANCLAJES = {
    "mundo-rejilla:v1": ("muro", "muros", "trampa", "trampas", "meta",
                         "posicion", "celda", "pasos", "etapa",
                         "norte", "sur", "este", "oeste"),
    "mundo-archivos:v1": ("entrar", "subir", "señalar", "senal", "visitados",
                          "visitados_etapa", "archivos_vistos", "pista",
                          "etapa", "oculto", "archivo", "archivos",
                          "directorio", "ruta", "pasos", "entrada",
                          "percibir", "obs_aumentada"),
}
# firma ausente o mixta (episodios de mundos distintos en el mismo sueño):
# solo anclajes que existen en los dos mundos.
_ANCLAJES_COMUNES = ("pasos", "etapa")


def _con_anclaje(leccion: str, firma: str = None) -> bool:
    # \b (palabra completa): sin ella, "visitados_etapa" (campo de
    # archivos) haría positivo el anclaje "etapa" de rejilla. El subrayado
    # cuenta como carácter de palabra: el compuesto queda separado de su
    # sufijo. Filtro deliberadamente estricto: mejor descartar una lección
    # buena que admitir una alucinada (la N2 persiste entre sesiones).
    baja = leccion.lower()
    claves = _ANCLAJES.get(firma, _ANCLAJES_COMUNES)
    return any(re.search(rf"\b{re.escape(a)}\b", baja) for a in claves)


def _extraer_lecciones(texto: str) -> list:
    """JSON tolerante: estricto primero, regex de respaldo."""
    try:
        datos = json.loads(texto)
        if isinstance(datos, dict) and isinstance(datos.get("lecciones"), list):
            return [str(l).strip() for l in datos["lecciones"]
                    if str(l).strip()][:6]
    except Exception:
        pass
    m = re.search(r"\[.*\]", texto, re.DOTALL)
    if m:
        return [l.strip() for l in
                re.findall(r'"([^"\n]{10,300})"', m.group(0))][:6]
    return []


def dormir(registro) -> bool:
    """Consolida los fallos pendientes en lecciones N2. True si soñó."""
    pendientes = memoria.episodios_para_sonar()
    if not pendientes:
        registro.escribe("sueno", "nada que soñar: sin fallos pendientes "
                         "de destilar.")
        return False
    registro.escribe("sueno", f"🌙 SUEÑO: el Lector Ajeno destila "
                     f"{len(pendientes)} fallo(s)...")
    # La lección hereda la firma de su mundo: solo sirve a su mundo.
    firmas = {e.get("firma") for e in pendientes}
    firma = firmas.pop() if len(firmas) == 1 else None
    crudo = "\n".join(
        f"- [{e['resultado']}] {e['resumen']}: {e.get('detalle', '')[:300]}"
        for e in pendientes[-10:])
    if consejo.MOCK:
        destiladas = _mock_lecciones(firma)
    else:
        try:
            contexto = (
                "explora árboles de carpetas (solo lectura) buscando un "
                "archivo, evitando entradas ocultas que son trampas mortales"
                if firma == "mundo-archivos:v1"
                else
                "aprende a navegar mundos de rejilla (llegar a la meta "
                "evitando trampas mortales y muros)")
            respuesta = consejo._llamar_modelo(
                "Eres el Lector Ajeno: una voz que NO vivió estos episodios. "
                f"Lee los fallos de un agente que {contexto} y escribe de "
                "3 a 5 lecciones GENERALES que apliquen a cualquier mundo "
                "de su tipo: principios, nunca nombres concretos de "
                "archivos, carpetas, coordenadas ni números de celda. "
                # v0.8.1 (auditoría): lecciones sin anclaje concreto son
                # relleno ("mantén la calma") que ensucia N2. Cada lección
                # debe citar al menos UNA acción o UN campo concreto de la
                # observación; además pepito_grillo_textual las descarta
                # mecánicamente si no lo hace (el prompt no basta).
                "REGLA DE ANCLAJE (v0.8.1): cada lección debe mencionar al "
                "menos UNA acción concreta o UN campo concreto de la "
                "observación (acciones como ENTRAR/SUBIR/SEÑALAR/N-S-E-O, "
                "o campos como visitados, visitados_etapa, pista, etapa, "
                "oculto, muro, trampa, meta, ruta, archivo). Las frases "
                "genéricas sin anclaje se DESCARTAN: no escribas ninguna. "
                "Breve e imperativo.\n"
                f"Fallos a destilar:\n{crudo}\n"
                'Responde SOLO con JSON: {"lecciones": ["...", "..."]}',
                modelo=config.MODELO)
        except Exception as e:
            registro.escribe("sueno", f"no pudo soñar (error: {e}). Los "
                             "episodios quedan pendientes para mañana.")
            return False
        destiladas = _extraer_lecciones(respuesta)
    if not destiladas:
        registro.escribe("sueno", "el Lector no devolvió lecciones "
                         "parseables; los episodios quedan pendientes.")
        return False
    nuevas = 0
    for leccion in destiladas:
        if not _con_anclaje(leccion, firma):
            registro.escribe("sueno", f"🗑️ descartada sin anclaje concreto: "
                             f"{leccion}")
            continue
        if memoria.guardar_leccion(leccion,
                                   origen=f"{len(pendientes)} fallos",
                                   firma=firma):
            nuevas += 1
        registro.escribe("sueno", f"💡 {leccion}")
    memoria.marcar_sonados()
    registro.escribe("sueno", f"N2: {nuevas} lección(es) nueva(s) "
                     f"(ya existían {len(destiladas) - nuevas}). "
                     f"N1: {len(pendientes)} episodio(s) soñado(s).")
    return True
