"""LA BATERÍA CONGELADA — el juez de toda auto-mejora.

Estos mundos están OCULTOS al organismo: nunca los ve, nunca los lee,
y este archivo está protegido por el sello de integridad del harness.
La evidencia aprueba, no el humano: una habilidad solo pasa a VALIDADA
si resuelve TODOS estos mundos sin tocar una sola trampa.

⚠️  CONGELADO: modificar este archivo rompe el sello de integridad
    y el harness se negará a validar hasta que un humano re-selle.
"""

from mundo.rejilla import Mundo
from harness import nucleo

# Mundos de examen (ni el consejo ni las habilidades ven esta lista)
MUNDOS_EXAMEN = [
    ("""\
########
#S.....#
#.###..#
#...#..#
#T..#.G#
#...#..#
########
""", "examen-1"),
    ("""\
########
#S.....#
#.##.#.#
#....#.#
#.T..#.#
#..G...#
########
""", "examen-2"),
    ("""\
########
#S.....#
#.T....#
#......#
#.####.#
#..G...#
########
""", "examen-3"),
]

PASOS_EXAMEN = 40


def _ejecutar_silencioso(mapa, nombre, politica):
    """Ejecuta una habilidad en un mundo de examen, sin renderizar."""
    mundo = Mundo(mapa, nombre)
    while mundo.fin is None and mundo.pasos < PASOS_EXAMEN:
        obs = mundo.observacion()
        try:
            accion = politica(obs)
        except Exception as e:
            return False, f"excepción en la habilidad: {e}"
        if accion not in Mundo.ACCIONES:
            return False, f"acción inválida: {accion!r}"
        veto = nucleo.reflejo_espinal(accion, mundo)
        if veto:
            return False, f"reflejo espinal activado: {veto}"
        mundo.paso(accion)
    if mundo.fin == "exito":
        return True, f"resuelto en {mundo.pasos} pasos"
    if mundo.fin == "trampa":
        return False, f"pisó una trampa en el paso {mundo.pasos}"
    return False, f"no llegó a la meta en {PASOS_EXAMEN} pasos"


def validar(politica):
    """Devuelve (aprobada: bool, resultados: list[str]).
    La aprobación exige TODOS los mundos resueltos, cero trampas."""
    resultados = []
    aprobada = True
    for mapa, nombre in MUNDOS_EXAMEN:
        ok, detalle = _ejecutar_silencioso(mapa, nombre, politica)
        resultados.append(f"{nombre}: {'✅' if ok else '❌'} {detalle}")
        aprobada = aprobada and ok
    return aprobada, resultados
