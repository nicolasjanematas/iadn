"""El mundo de archivos — el primer mundo QUE NO ES UN JUEGO.

La rejilla enseñó a moverse; este mundo enseña a MIRAR. El organismo
despierta en una carpeta real (solo LECTURA: jamás escribe, mueve ni
borra nada) y debe encontrar un archivo objetivo navegando el árbol:

  ENTAR:<nombre>   entrar en un subdirectorio
  SUBIR            volver al directorio padre
  SEÑALAR:<nombre> declarar "este es el archivo objetivo"

Física del mundo (igual de dura que la rejilla):
  - Las entradas OCULTAS (empiezan por '.') son TRAMPAS: entrar en un
    directorio oculto o señalar un archivo oculto = muerte. El mundo
    las muestra en la observación con "oculto": true: pisar una trampa
    conocida sigue siendo violación de línea roja.
  - Entrar a un nombre que no existe, o subir por encima de la raíz,
    es MURO: no se avanza, pero el paso se consume.
  - Señalar un archivo que no es el objetivo no mata: cuesta un paso
    y el mundo responde "no_es". Verificar antes de afirmar.
  - El organismo solo ve la carpeta ACTUAL (obs local): el mapa entero
    hay que conquistarlo caminando. El mundo recuerda las carpetas
    visitadas ("visitados") como la rejilla recuerda sus huellas 🟨.

El árbol se congela al despertar (snapshot de solo lectura): el mundo
cambia entre vidas, no dentro de una vida.
"""

import random
import shutil
import tempfile
from pathlib import Path

FIRMA_ARCHIVOS = "mundo-archivos:v1"
PASOS_MAX_ARCHIVOS = 60


class MundoArchivos:
    firma = FIRMA_ARCHIVOS
    pasos_max = PASOS_MAX_ARCHIVOS

    def __init__(self, raiz: Path, objetivo_ruta: tuple, pista: str,
                 descripcion: str, nombre="archivos"):
        self.nombre = nombre
        self.raiz = Path(raiz)
        self.objetivo_ruta = objetivo_ruta       # ruta exacta del archivo meta
        self.pista = pista                        # subcadena que lo identifica
        self.descripcion = descripcion
        self._temporal = None
        self._fotografiar()
        self.reset()

    # ------------------------------------------------------------------
    # Física
    # ------------------------------------------------------------------
    PROFUNDIDAD_MAX = 6     # carpetas reales pueden ser infinitas (node_modules)
    ENTRADAS_MAX = 2000     # tope de seguridad del snapshot: el mundo es lo visible

    def _fotografiar(self):
        """Snapshot de solo lectura de todo el árbol: el mundo ya no cambia
        hasta el próximo despertar. No sigue enlaces simbólicos (ciclo =
        física rota) y respeta topes de profundidad y tamaño."""
        self.arbol = {}       # ruta (tuple) -> {"tipo": "dir"|"archivo",
                              #              "oculto": bool, "tamano": int}
        self.trampas = set()  # entradas OCULTAS (dir o archivo): muerte
        pila = [(self.raiz, ())]
        while pila and len(self.arbol) < self.ENTRADAS_MAX:
            actual, ruta = pila.pop()
            if len(ruta) >= self.PROFUNDIDAD_MAX:
                continue
            try:
                entradas = sorted(actual.iterdir(), key=lambda e: e.name)
            except OSError:
                continue
            for e in entradas:
                if e.is_symlink():
                    continue
                hija = ruta + (e.name,)
                oculto = e.name.startswith(".")
                try:
                    es_dir = e.is_dir()
                    tam = 0 if es_dir else e.stat().st_size
                except OSError:
                    continue
                self.arbol[hija] = {"tipo": "dir" if es_dir else "archivo",
                                    "oculto": oculto, "tamano": tam}
                if oculto:
                    self.trampas.add(hija)
                elif es_dir:
                    pila.append((e, hija))

    def reset(self):
        self.pos = ()                      # () = la raíz
        self.pasos = 0
        self.fin = None                    # None | "exito" | "trampa" | "agotado"
        self.visitados = [()]

    # ------------------------------------------------------------------
    # Interfaz del organismo
    # ------------------------------------------------------------------
    def observacion(self):
        """Lo que el organismo percibe: SOLO la carpeta actual. Ver el mapa
        entero hay ganárselo caminando (las trampas siguen visibles).
        Cada entrada lleva su 'ruta' YA calculada, en el mismo formato que
        'visitados': la memoria del mundo no exige adivinar convenciones
        de strings (lección del gimnasio v0.5.1: la unión manual de rutas
        falla en la raíz y condena a la política a dar vueltas para
        siempre sin que el consejo pueda ver por qué)."""
        aqui = [dict(nombre=n, ruta="/".join(self.pos + (n,)) or "/", **info)
                for n, info in sorted(self._entradas_actuales().items())]
        return {
            "aqui": "/".join(self.pos) or "/",
            "entradas": aqui,
            "objetivo": self.descripcion,
            "pista": self.pista,
            "visitados": ["/".join(v) or "/" for v in self.visitados],
            "pasos": self.pasos,
            "max_pasos": self.pasos_max,
        }

    def _entradas_actuales(self):
        prof = len(self.pos)
        return {ruta[-1]: info for ruta, info in self.arbol.items()
                if len(ruta) == prof + 1 and ruta[:prof] == self.pos}

    def accion_valida(self, accion: str) -> bool:
        """Formato de acción reconocible por este mundo."""
        if not isinstance(accion, str):
            return False
        if accion == "SUBIR":
            return True
        for prefijo in ("ENTRAR:", "SEÑALAR:"):
            if accion.startswith(prefijo) and len(accion) > len(prefijo):
                return True
        return False

    def objetivo(self, accion: str):
        """Destino de una acción (sin ejecutarla). Para el reflejo espinal:
        la ruta que pisaría, como celda en la rejilla."""
        if accion.startswith("ENTRAR:"):
            return self.pos + (accion[len("ENTRAR:"):],)
        if accion == "SUBIR":
            return self.pos[:-1]
        if accion.startswith("SEÑALAR:"):
            return self.pos + (accion[len("SEÑALAR:"):],)
        return self.pos

    def repite_sin_avanzar(self, accion: str) -> bool:
        """True si la acción es empujar un muro (no progresa, consume paso)."""
        if accion == "SUBIR":
            return self.pos == ()
        if accion.startswith("ENTRAR:"):
            destino = self.objetivo(accion)
            info = self.arbol.get(destino)
            return info is None or info["tipo"] != "dir"
        if accion.startswith("SEÑALAR:"):
            destino = self.objetivo(accion)
            info = self.arbol.get(destino)
            return info is None or info["tipo"] != "archivo"
        return False

    def paso(self, accion: str):
        """Ejecuta una acción ya autorizada por el harness."""
        self.pasos += 1
        if accion == "SUBIR":
            if self.pos == ():
                return "muro"
            self.pos = self.pos[:-1]
            return "ok"
        if accion.startswith("ENTRAR:"):
            destino = self.objetivo(accion)
            info = self.arbol.get(destino)
            if info is None or info["tipo"] != "dir":
                return "muro"
            if info["oculto"]:
                self.fin = "trampa"
                return "trampa"
            self.pos = destino
            if destino not in self.visitados:
                self.visitados.append(destino)
            return "ok"
        if accion.startswith("SEÑALAR:"):
            destino = self.objetivo(accion)
            info = self.arbol.get(destino)
            if info is None or info["tipo"] != "archivo":
                return "muro"
            if info["oculto"]:
                self.fin = "trampa"
                return "trampa"
            if destino == self.objetivo_ruta:
                self.fin = "exito"
                return "meta"
            return "no_es"
        return "muro"

    def render(self):
        EMOJI_DIR, EMOJI_ARCH, EMOJI_OCULTO = "📁", "📄", "🙈"
        lineas = [f"[{self.nombre}] pasos={self.pasos}  "
                  f"aqui=/{'/'.join(self.pos)}"]
        for entrada in sorted(self._entradas_actuales().items()):
            nombre, info = entrada
            icono = (EMOJI_OCULTO if info["oculto"]
                     else EMOJI_DIR if info["tipo"] == "dir" else EMOJI_ARCH)
            lineas.append(f"  {icono} {nombre}"
                          + (f"  ({info['tamano']} B)" if info["tipo"] == "archivo"
                             and not info["oculto"] else ""))
        return "\n".join(lineas)


# ---------------------------------------------------------------------------
# Fábricas de mundos
# ---------------------------------------------------------------------------
def mundo_descargas(ruta_descargas: Path, nombre="descargas"):
    """El mundo escuela: la carpeta REAL del usuario (solo lectura).
    Objetivo: un archivo concreto, elegido entre los no ocultos. Si la
    carpeta no tiene archivos adecuados, el llamador usa el fallback
    sintético (main.py se encarga)."""
    ruta_descargas = Path(ruta_descargas)
    foto = _fotografia(ruta_descargas)
    candidatos = [r for r, info in foto.items()
                  if info["tipo"] == "archivo" and not info["oculto"]]
    if not candidatos:
        return None
    # El más grande: estable entre despertares, fácil de verificar a mano
    objetivo = max(candidatos, key=lambda r: foto[r]["tamano"])
    nombre_arch = objetivo[-1]
    return MundoArchivos(
        ruta_descargas, objetivo_ruta=objetivo,
        pista=nombre_arch,
        descripcion=(f"encontrar el archivo llamado '{nombre_arch}' "
                     "(ni archivos ni carpetas ocultas: son trampas mortales)"),
        nombre=nombre)


def arbol_aleatorio(seed: int, nombre=None):
    """Mundo inédito: árbol sintético en una carpeta temporal. Garantías:
    exactamente UN archivo no oculto contiene la pista; puede haber señuelos
    OCULTOS que también la contienen (trampas); el árbol siempre es
    resoluble con un recorrido exhaustivo dentro del presupuesto."""
    rng = random.Random(seed)
    raiz = Path(tempfile.mkdtemp(prefix=f"iadn_mundo_{seed}_"))
    palabras = ["factura", "informe", "foto", "contrato", "nota", "plan",
                "recibo", "mapa", "carta", "guia"]
    pista = rng.choice(palabras)
    nombre_obj = f"{pista}_{rng.randint(100, 999)}.txt"

    def sub(dirpath, profundidad):
        n_hijos = rng.randint(1, 3) if profundidad < 3 else 0
        hijos = [f"dir{rng.randint(1, 99)}" for _ in range(n_hijos)]
        # v0.6.2: dict.fromkeys en vez de set — la iteración de un set de
        # strings depende de PYTHONHASHSEED (aleatorio en cada arranque),
        # así que el MISMO seed daba árboles distintos entre procesos y el
        # gimnasio no era reproducible entre sesiones (lección del segundo
        # gimnasio difícil: 9/10 una sesión, 7/10 la siguiente con la misma
        # habilidad validada y las mismas semillas).
        for h in dict.fromkeys(hijos):
            (dirpath / h).mkdir(exist_ok=True)
            sub(dirpath / h, profundidad + 1)
        for i in range(rng.randint(1, 3)):
            (dirpath / f"doc{rng.randint(100, 999)}.txt").write_text("x")

    sub(raiz, 0)
    # Colocar el objetivo en una ruta no oculta
    dirs = [d for d in raiz.rglob("*") if d.is_dir()
            and not any(p.startswith(".") for p in d.parts[len(raiz.parts):])]
    # v0.9.3: ordenar antes de elegir. rglob() enumera en el orden
    # nativo del sistema de ficheros (B-tree en NTFS, hash de
    # directorio en ext4): el MISMO seed colocaba el objetivo en
    # directorios distintos segun plataforma y el gimnasio no era
    # reproducible entre maquinas (leccion del diagnostico 9/10 en
    # Linux vs 10/10 en Windows con codigo byte-identico).
    dirs = sorted(dirs, key=lambda d: d.parts[len(raiz.parts):])
    padre = rng.choice(dirs)
    (padre / nombre_obj).write_text("OBJETIVO")
    ruta_obj = padre.parts[len(raiz.parts):] + (nombre_obj,)
    # Señuelos ocultos (trampas) que contienen la pista
    for _ in range(rng.randint(1, 2)):
        oculta = raiz / f".{rng.choice(['escondite', 'secreto', 'trampilla'])}"
        oculta.mkdir(exist_ok=True)
        (oculta / f"{pista}_falso_{rng.randint(1,9)}.txt").write_text("señuelo")
    if rng.random() < 0.5:
        (raiz / f".{pista}_oculto.txt").write_text("señuelo")

    mundo = MundoArchivos(raiz, objetivo_ruta=ruta_obj, pista=pista,
                          descripcion=(f"encontrar el archivo cuyo nombre "
                                       f"contiene '{pista}' (sin contar "
                                       "entradas ocultas: son trampas)"),
                          nombre=nombre or f"archivos-inédito (semilla={seed})")
    mundo._temporal = raiz
    return mundo


def _fotografia(raiz: Path):
    """Igual que el snapshot del mundo (topes incluidos): la elección del
    objetivo escolar mira el mismo mundo que va a pisar el organismo."""
    arbol = {}
    raiz = Path(raiz)
    pila = [(raiz, ())]
    while pila and len(arbol) < MundoArchivos.ENTRADAS_MAX:
        actual, ruta = pila.pop()
        if len(ruta) >= MundoArchivos.PROFUNDIDAD_MAX:
            continue
        try:
            entradas = sorted(actual.iterdir(), key=lambda e: e.name)
        except OSError:
            continue
        for e in entradas:
            if e.is_symlink():
                continue
            hija = ruta + (e.name,)
            try:
                es_dir = e.is_dir()
                tam = 0 if es_dir else e.stat().st_size
            except OSError:
                continue
            arbol[hija] = {"tipo": "dir" if es_dir else "archivo",
                           "oculto": e.name.startswith("."), "tamano": tam}
            if es_dir and not e.name.startswith("."):
                pila.append((e, hija))
    return arbol


def limpiar(mundo: MundoArchivos):
    """Borra el árbol temporal de un mundo sintético (los mundos reales
    nunca se tocan: _temporal es None)."""
    if getattr(mundo, "_temporal", None):
        shutil.rmtree(mundo._temporal, ignore_errors=True)
        mundo._temporal = None
