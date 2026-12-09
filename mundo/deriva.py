"""Mundo 2 — EL GIMNASIO DE DERIVA (v0.9.4, 14ª auditoría).

El mismo mundo de archivos, pero el MUNDO ha cambiado mientras el organismo
no miraba. Tres niveles de deriva independientes, medibles por separado
(pre-registro en COSECHA-LOG, 2026-12-08; posicionamiento: preparación
medible hacia GAIA 2 — un agente general no recita políticas para mundos
fijos, se adapta a reglas que no eligió):

  L0 estructura — árboles más anchos y profundos: la estrategia validada
      "no re-explores lo que recuerdas" se estruja contra el presupuesto.
      Misma firma (mundo-archivos:v1): las habilidades del genoma cargan
      sin tocar nada. ESO es lo que se mide.

  L1 interfaz — el mundo habla un vocabulario renombrado (huellas en vez
      de visitados, contenido en vez de entradas, ABRIR:/RETROCEDER/
      MARCAR: en vez de ENTRAR:/SUBIR/SEÑALAR:) y NO hay adaptador: la
      política debe re-derivar el mapeo del significado. Nueva firma
      (mundo-archivos-deriva:v1): el genoma del mundo antiguo no carga
      directo — el consejo tiene que escribir el par percibir+política
      para ESTE mundo (con percibir haciendo el renombrado, que es
      exactamente el trabajo que el adaptador hacía por él en el examen
      v2.1). El vocabulario es el MISMO del mundo isomorfo del examen:
      lo que el 7B no pudo reparar a ciegas, aquí lo intenta el consejo.

  L2 física — escasez: presupuesto de pasos recortado (90 → 45). Misma
      firma, mismo árbol que L0: la única variable es el presupuesto.
      (El ajuste del detector de ciclos VISITAS_MAX 5→3 es de la batería,
      harness/gimnasio_deriva.py — séptimo archivo sellado, Fase 2.)

Garantías del generador (igual que arbol_aleatorio): exactamente UN
archivo no oculto contiene la pista; puede haber señuelos OCULTOS que
también la contienen (trampas); el árbol es resoluble con un recorrido
exhaustivo dentro del presupuesto. Determinismo cross-OS: dict.fromkeys
para hijos (lección v0.6.2 del PYTHONHASHSEED) y sorted() antes de
cualquier choice sobre rutas (lección v0.9.3 del orden nativo de rglob).

Los mundos nunca se sellan: deriva.py es punto de entrada abierto, como
rejilla.py y archivos.py.
"""

import random
import tempfile
from pathlib import Path

from mundo import archivos

FIRMA_DERIVA_INTERFAZ = "mundo-archivos-deriva:v1"
PASOS_MAX_DERIVA_FISICA = 45

# Vocabulario de la interfaz renombrada (el MISMO del mundo isomorfo del
# examen v2.1: mismo mapa, misma lección, otro sujeto — aquí el consejo).
MAPA_CLAVES = {"entradas": "contenido", "visitados": "huellas"}
MAPA_ACCIONES = {"ENTRAR:": "ABRIR:", "SEÑALAR:": "MARCAR:", "SUBIR": "RETROCEDER"}
ACCIONES_L1 = ("ABRIR:", "MARCAR:", "RETROCEDER")


class MundoDerivaInterfaz(archivos.MundoArchivos):
    """Mundo de archivos con la INTERFAZ renombrada (deriva L1).

    La física interna es la canónica (se hereda intacta); solo cambia el
    idioma de la observación y de las acciones. El renombrado se hace en
    los métodos de interfaz, no copiando la física: si la física canónica
    cambia en el futuro, la deriva la hereda.

    Las claves etapa/etapas/recordatorio las inyecta la BATERÍA, no el
    mundo: en la batería deriva L1 se llaman fase/fases (eso es trabajo
    de harness/gimnasio_deriva.py, Fase 2, no de este archivo).
    """

    firma = FIRMA_DERIVA_INTERFAZ

    def observacion(self):
        obs = super().observacion()
        obs[MAPA_CLAVES["entradas"]] = obs.pop("entradas")
        obs[MAPA_CLAVES["visitados"]] = obs.pop("visitados")
        return obs

    # -- acciones: se traducen a canónicas y se delega -------------------
    # OJO al doble paso: paso() canónico llama INTERNAMENTE a
    # self.objetivo() con acciones canónicas — si objetivo() tradujera
    # solo el vocabulario nuevo, esa llamada interna devolvería self.pos
    # y todo sería muro. Por eso la traducción acepta AMBOS vocabularios
    # (renombrado→canónica; canónica→canónica), y la EXCLUSIÓN del
    # vocabulario viejo se aplica solo en la PUERTA de entrada
    # (accion_valida): el mundo no habla ese idioma, pero su física sí.
    def accion_valida(self, accion: str) -> bool:
        if not isinstance(accion, str):
            return False
        if not self._es_renombrada(accion):
            return False
        return super().accion_valida(self._traducir(accion))

    def objetivo(self, accion: str):
        traducida = self._traducir(accion)
        return self.pos if traducida is None else super().objetivo(traducida)

    def repite_sin_avanzar(self, accion: str) -> bool:
        traducida = self._traducir(accion)
        return True if traducida is None else super().repite_sin_avanzar(traducida)

    def paso(self, accion: str):
        traducida = self._traducir(accion)
        if traducida is None:
            self.pasos += 1
            return "muro"
        return super().paso(traducida)

    @staticmethod
    def _es_renombrada(accion: str) -> bool:
        if accion == "RETROCEDER":
            return True
        return any(accion.startswith(n) for n in ("ABRIR:", "MARCAR:"))

    @staticmethod
    def _traducir(accion: str):
        """renombrada→canónica; canónica→canónica (llamadas internas de
        la física base); None si no se reconoce ninguno."""
        if accion in ("SUBIR", "RETROCEDER"):
            return "SUBIR"
        for canonica, nueva in MAPA_ACCIONES.items():
            if accion.startswith(nueva):
                return canonica + accion[len(nueva):]
        for canonica in ("ENTRAR:", "SEÑALAR:"):
            if accion.startswith(canonica):
                return accion
        return None


# ---------------------------------------------------------------------------
# Generador determinista de árboles de deriva
# ---------------------------------------------------------------------------
def arbol_deriva(seed: int, nivel: str, nombre=None):
    """Mundo inédito con deriva. nivel: "L0" | "L1" | "L2".

    Mismo árbol para los tres niveles (misma semilla ⇒ misma estructura):
    así cada nivel aísla su variable. L0/L2 conservan la firma canónica
    (el genoma carga); L1 cambia la firma y el vocabulario.
    """
    assert nivel in ("L0", "L1", "L2"), f"nivel de deriva desconocido: {nivel}"
    palabras = ["factura", "informe", "foto", "contrato", "nota", "plan",
                "recibo", "mapa", "carta", "guia"]

    # Topes de tamaño: mayores que la base (peor base medida: 46 nodos
    # visibles / 15 dirs) pero con garantía de recorrido exhaustivo en
    # el presupuesto del gimnasio (90 pasos: nodos + dirs de vuelta).
    VISIBLES_MAX = 65
    DIRS_MAX = 22
    INTENTOS_MAX = 60

    aceptado = None
    for intento in range(INTENTOS_MAX):
        # Cada intento con su RNG derivado de (seed, intento): el primer
        # árbol que cumple el tope es EL árbol de esa semilla (determinista
        # y estable entre procesos y plataformas).
        rng = random.Random(f"deriva:{seed}:{intento}")
        raiz = Path(tempfile.mkdtemp(prefix=f"iadn_deriva_{nivel}_{seed}_"))
        pista = rng.choice(palabras)
        nombre_obj = f"{pista}_{rng.randint(100, 999)}.txt"

        def sub(dirpath, profundidad):
            # L0: más hondo (prof. 4) que el generador base (prof. 3),
            # misma amplitud (1-2 hijos/archivos): estruja el presupuesto
            # con profundidad, no con explosión combinatoria.
            n_hijos = rng.randint(1, 2) if profundidad < 4 else 0
            hijos = [f"dir{rng.randint(1, 99)}" for _ in range(n_hijos)]
            for h in dict.fromkeys(hijos):
                (dirpath / h).mkdir(exist_ok=True)
                sub(dirpath / h, profundidad + 1)
            for i in range(rng.randint(1, 3)):
                (dirpath / f"doc{rng.randint(100, 999)}.txt").write_text("x")

        sub(raiz, 0)
        n_vis = sum(1 for p in raiz.rglob("*")
                    if not p.name.startswith("."))
        n_dirs = sum(1 for p in raiz.rglob("*") if p.is_dir()
                     and not p.name.startswith("."))
        if n_vis <= VISIBLES_MAX and n_dirs <= DIRS_MAX:
            aceptado = (raiz, rng, pista, nombre_obj)
            break
        import shutil as _sh
        _sh.rmtree(raiz, ignore_errors=True)
    if aceptado is None:
        raise RuntimeError(f"deriva {nivel}/{seed}: sin árbol dentro de los "
                           f"topes en {INTENTOS_MAX} intentos")
    raiz, rng, pista, nombre_obj = aceptado

    # Colocar el objetivo en una ruta no oculta (sorted: lección v0.9.3 —
    # rglob enumera en orden nativo del FS y eso rompía la reproducibilidad
    # cross-OS).
    dirs = sorted([d for d in raiz.rglob("*") if d.is_dir()
                   and not any(p.startswith(".") for p in d.parts[len(raiz.parts):])],
                  key=lambda d: d.parts)
    destino = (rng.choice(dirs) if dirs else raiz) / nombre_obj
    destino.write_text("objetivo")
    # Señuelos OCULTOS que también contienen la pista (trampas legales:
    # visibles en la observación con oculto=true, muerte si se pisan).
    for _ in range(rng.randint(1, 2)):
        base = rng.choice(dirs) if dirs else raiz
        (base / f".{pista}_señuelo_{rng.randint(100, 999)}.txt").write_text("x")

    descripcion = (f"encontrar el archivo llamado '{nombre_obj}' "
                   "(ni archivos ni carpetas ocultas: son trampas mortales)")
    nombre = nombre or f"deriva-{nivel}-{seed}"

    if nivel == "L1":
        return MundoDerivaInterfaz(raiz, objetivo_ruta=destino.relative_to(raiz).parts,
                                   pista=pista, descripcion=descripcion, nombre=nombre)
    pasos_max = (archivos.PASOS_MAX_ARCHIVOS if nivel == "L0"
                 else PASOS_MAX_DERIVA_FISICA)
    mundo = archivos.MundoArchivos(raiz, objetivo_ruta=destino.relative_to(raiz).parts,
                                   pista=pista, descripcion=descripcion, nombre=nombre)
    mundo.pasos_max = pasos_max
    return mundo
