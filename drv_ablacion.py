import sys, os
sys.path.insert(0, os.getcwd())
brazo = sys.argv[1]
import config
if brazo == "A":
    config.ORGANOS = False
    config.MEMORIA_MANUAL = False
elif brazo == "C":
    config.ORGANOS = True
    config.MEMORIA_MANUAL = False
from harness import nucleo
from organismo import consejo, sombra, sueno
import main
consejo.MOCK = True
sombra.MOCK = True
nucleo.verificar_integridad()
registro = nucleo.Registro()
dispensador = nucleo.Dispensador(registro)
print("===== BRAZO " + brazo + " =====")
main.entrenar(registro, dispensador, "mundo-archivos:v1", ciclos=2, dificil=True, sombra_activa=False)
