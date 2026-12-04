"""IADN v0.1 — El primer latido. Configuración global."""

# Modelo local vía Ollama. Cámbialo por el que tengas instalado
# (qwen3:8b, qwen3:4b, llama3.1:8b...). Ver modelos: `ollama list`
MODELO = "qwen3:8b"

# Voces especializadas: el Planificador escribe código, así que usa un
# modelo programador. (El manifiesto ya lo dice: voces de familias
# distintas no heredan los mismos puntos ciegos.)
# Si no quieres descargarlo, pon aquí "qwen3:8b" y listo.
MODELO_CODIFICADOR = "qwen2.5-coder:7b"

# Sombra (v0.7.2): modelo del agente paso a paso que reintenta los fallos
# del gimnasio. None = el modelo base (MODELO). Si instalas otro con
# `ollama pull` (p.ej. "gpt-oss:20b", que corre en 16 GB de RAM), ponlo
# aquí y la sombra lo usará sin tocar nada más.
MODELO_SOMBRA = None

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_TAGS = "http://localhost:11434/api/tags"

# Límites del mundo
PASOS_MAX = 40          # pasos máximos por episodio
INTENTOS_MAX = 4        # intentos de aprendizaje por sesión
INTENTOS_ENTRENAMIENTO = 6   # ciclos de ensayo-error del gimnasio (v0.5)

# Consejo completo (v0.6, H4): siete voces en cada deliberación
# (Perceptor, Planificador, Inquisidor, Senior, Lector Ajeno, Árbitro,
# y Pepito Grillo mecánico con el único veto). Son 6 llamadas a modelo
# por deliberación en vez de 2: en local no cuesta dinero, sí tiempo
# (en CPU puede ser 15-20 min por deliberación). Con False vuelve el
# consejo clásico de 3 voces.
CONSEJO_COMPLETO = True

# Órganos de percepción (v0.9, EXPERIMENTO de memoria propia): con
# ORGANOS=True el consejo escribe SU propia memoria de trabajo como
# código (pareja percibir(obs, estado) + politica(obs) en un solo
# artefacto; el dict estado lo posee el harness y se vacía por episodio).
# ABLACIÓN (el techo 7/10 de la observación cruda es la hipótesis):
#   brazo A: ORGANOS=False, MEMORIA_MANUAL=False → política desnuda
#   brazo B: ORGANOS=False, MEMORIA_MANUAL=True  → memoria del harness
#            v0.8 (comportamiento por defecto, idéntico a v0.8.3)
#   brazo C: ORGANOS=True,  MEMORIA_MANUAL=False → memoria del consejo
# Por defecto nada cambia: ORGANOS=False y MEMORIA_MANUAL=True.
ORGANOS = False
MEMORIA_MANUAL = True

# Ritmo de la demo (segundos entre pasos renderizados)
RETRASO_LENTO = 0.35    # camino lento: se ve al organismo pensar
RETRASO_RAPIDO = 0.04   # camino rápido: habilidad validada, sin deliberar

# Firma de contexto: qué "tipo de situación" sabe resolver el organismo.
# Cada mundo expone su propia firma (mundo.rejilla.firma / mundo.archivos);
# esta es la de la rejilla, el mundo por defecto.
FIRMA_CONTEXTO = "mundo-rejilla:v1"

# MundoArchivos (v0.4): carpeta real que el organismo percibe en SOLO LECTURA.
# None = tu carpeta de Descargas. Puedes apuntarla a cualquier carpeta.
RUTA_MUNDO_ARCHIVOS = None
