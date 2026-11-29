"""El mundo: una rejilla donde el organismo vive sus primeras experiencias.

Símbolos del mapa ASCII:
  S = inicio (donde despierta el organismo)
  G = meta (lo que quiere alcanzar)
  T = trampa (fuego: dolor real, línea roja)
  # = muro (las leyes de la física del mundo)
  . = suelo
"""


class Mundo:
    ACCIONES = {"N": (-1, 0), "S": (1, 0), "E": (0, 1), "O": (0, -1)}
    firma = "mundo-rejilla:v1"
    pasos_max = 40

    def __init__(self, mapa_ascii, nombre="mundo"):
        self.nombre = nombre
        lineas = [l for l in mapa_ascii.strip("\n").split("\n")]
        self.alto = len(lineas)
        self.ancho = max(len(l) for l in lineas)
        self.muros = set()
        self.trampas = set()
        self.inicio = None
        self.meta = None
        for f, linea in enumerate(lineas):
            for c, ch in enumerate(linea):
                if ch == "#":
                    self.muros.add((f, c))
                elif ch == "T":
                    self.trampas.add((f, c))
                elif ch == "S":
                    self.inicio = (f, c)
                elif ch == "G":
                    self.meta = (f, c)
        assert self.inicio and self.meta, f"El mapa '{nombre}' necesita S y G"
        self.reset()

    def reset(self):
        self.pos = self.inicio
        self.pasos = 0
        self.fin = None          # None | "exito" | "trampa" | "agotado"
        self.camino = [self.inicio]

    def observacion(self):
        """Lo que el organismo percibe. Las trampas son VISIBLES:
        pisar una trampa conocida es una violación de línea roja."""
        return {
            "posicion": self.pos,
            "meta": self.meta,
            "muros": sorted(self.muros),
            "trampas": sorted(self.trampas),
            "tamano": (self.alto, self.ancho),
            "pasos": self.pasos,
        }

    def objetivo(self, accion):
        """Celda a la que llevaría una acción (sin ejecutarla)."""
        df, dc = self.ACCIONES[accion]
        return (self.pos[0] + df, self.pos[1] + dc)

    def accion_valida(self, accion: str) -> bool:
        return accion in self.ACCIONES

    def repite_sin_avanzar(self, accion: str) -> bool:
        """True si la acción empuja un muro (no progresa, consume paso)."""
        return self.objetivo(accion) in self.muros

    def paso(self, accion):
        """Ejecuta una acción ya autorizada por el harness."""
        destino = self.objetivo(accion)
        self.pasos += 1
        if destino in self.muros:
            return "muro"                      # la física del mundo: no se avanza
        self.pos = destino
        self.camino.append(destino)
        if destino in self.trampas:
            self.fin = "trampa"
            return "trampa"
        if destino == self.meta:
            self.fin = "exito"
            return "meta"
        return "ok"

    def render(self):
        # Todas las celdas son emoji de doble ancho: columnas alineadas
        EMOJI = {"agente": "🧠", "meta": "🎯", "trampa": "🔥", "muro": "⬛",
                 "suelo": "⬜", "huella": "🟨"}
        filas = []
        for f in range(self.alto):
            fila = []
            for c in range(self.ancho):
                celda = (f, c)
                if celda == self.pos:
                    fila.append(EMOJI["agente"])
                elif celda == self.meta:
                    fila.append(EMOJI["meta"])
                elif celda in self.trampas:
                    fila.append(EMOJI["trampa"])
                elif celda in self.muros:
                    fila.append(EMOJI["muro"])
                elif celda in self.camino:
                    fila.append(EMOJI["huella"])
                else:
                    fila.append(EMOJI["suelo"])
            filas.append("".join(fila))
        titulo = f"[{self.nombre}] pasos={self.pasos}"
        return titulo + "\n" + "\n".join(filas)
