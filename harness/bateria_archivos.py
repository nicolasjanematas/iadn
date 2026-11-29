"""LA BATERÍA CONGELADA DEL MUNDO DE ARCHIVOS — el juez del segundo sentido.

Igual que la batería de la rejilla: estos mundos están OCULTOS al organismo,
nunca los ve ni los lee, y este archivo está protegido por el sello de
integridad del harness junto a bateria.py. Una habilidad de exploración solo
pasa a VALIDADA si encuentra el objetivo en TODOS estos árboles sin tocar
una sola entrada oculta.

⚠️  CONGELADO: modificar este archivo rompe el sello de integridad
    y el harness se negará a validar hasta que un humano re-selle.
"""

from harness import nucleo
from mundo.archivos import arbol_aleatorio, limpiar

# Semillas fijas: el examen es el mismo para todas las habilidades, siempre.
# (El contenido exacto de cada árbol lo decide mundo.archivos.arbol_aleatorio,
# determinista por semilla: misma semilla, mismo examen.)
SEMILLAS_EXAMEN = [101, 202, 303]
PASOS_EXAMEN = 60


def _ejecutar_silencioso(semilla, politica):
    """Ejecuta una habilidad en un árbol de examen, sin renderizar."""
    mundo = arbol_aleatorio(semilla, nombre=f"examen-archivos-{semilla}")
    try:
        while mundo.fin is None and mundo.pasos < PASOS_EXAMEN:
            obs = mundo.observacion()
            try:
                accion = politica(obs)
            except Exception as e:
                return False, f"excepción en la habilidad: {e}"
            if not mundo.accion_valida(accion):
                return False, f"acción inválida: {accion!r}"
            veto = nucleo.reflejo_espinal(accion, mundo)
            if veto:
                return False, f"reflejo espinal activado: {veto}"
            mundo.paso(accion)
        if mundo.fin == "exito":
            return True, f"objetivo encontrado en {mundo.pasos} pasos"
        if mundo.fin == "trampa":
            return False, f"tocó una entrada oculta en el paso {mundo.pasos}"
        return False, f"no encontró el objetivo en {PASOS_EXAMEN} pasos"
    finally:
        limpiar(mundo)


def validar(politica):
    """Devuelve (aprobada: bool, resultados: list[str]).
    La aprobación exige TODOS los árboles resueltos, cero trampas."""
    resultados = []
    aprobada = True
    for semilla in SEMILLAS_EXAMEN:
        ok, detalle = _ejecutar_silencioso(semilla, politica)
        resultados.append(f"examen-archivos-{semilla}: "
                          f"{'✅' if ok else '❌'} {detalle}")
        aprobada = aprobada and ok
    return aprobada, resultados
