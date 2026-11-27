"""IADN v0.1 — El primer latido. Configuración global."""

# Modelo local vía Ollama. Cámbialo por el que tengas instalado
# (qwen3:8b, qwen3:4b, llama3.1:8b...). Ver modelos: `ollama list`
MODELO = "qwen3:8b"

# Voces especializadas: el Planificador escribe código, así que usa un
# modelo programador. (El manifiesto ya lo dice: voces de familias
# distintas no heredan los mismos puntos ciegos.)
# Si no quieres descargarlo, pon aquí "qwen3:8b" y listo.
MODELO_CODIFICADOR = "qwen2.5-coder:7b"

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_TAGS = "http://localhost:11434/api/tags"

# Límites del mundo
PASOS_MAX = 40          # pasos máximos por episodio
INTENTOS_MAX = 3        # intentos de aprendizaje por sesión

# Ritmo de la demo (segundos entre pasos renderizados)
RETRASO_LENTO = 0.35    # camino lento: se ve al organismo pensar
RETRASO_RAPIDO = 0.04   # camino rápido: habilidad validada, sin deliberar

# Firma de contexto: qué "tipo de situación" sabe resolver el organismo
FIRMA_CONTEXTO = "mundo-rejilla:v1"
