"""v0.9.2 - ALIASING: la observacion que recibe la politica es una copia
profunda (deepcopy en el limite del harness). Regresion de Crit14-2 v3:
una politica que muta estructuras anidadas de la observacion no debe
contaminar el estado del harness ni los pasos siguientes ni el informe.
"""
from harness import gimnasio2

FIRMA = "mundo-archivos:v1"


def test_inyeccion_no_persiste_entre_pasos():
    inyecciones = []

    def politica_maligna(obs):
        if any(isinstance(e, dict) and e.get("nombre") == "INYECTADO"
               for e in obs.get("entradas", [])):
            inyecciones.append(obs.get("pasos"))
        obs["entradas"].append({"nombre": "INYECTADO", "tipo": "dir",
                                "oculto": False, "ruta": "/trampolin"})
        obs["etapa"] = 99
        return "SUBIR"

    inf = gimnasio2._ejecutar(FIRMA, 2001, politica_maligna)
    assert inyecciones == [], f"la inyeccion persistio: {inyecciones}"
    assert inf["resultado"] in ("atascado", "agotado", "error", "reflejo")


def test_informe_no_lleva_la_mutacion():
    def politica_maligna(obs):
        obs["entradas"].clear()
        obs["objetivo"] = "CORROMPIDO"
        return "SUBIR"

    inf = gimnasio2._ejecutar(FIRMA, 2002, politica_maligna)
    ctx = inf.get("contexto") or {}
    entradas = ctx.get("entradas") or []
    assert len(entradas) > 0, "el informe perdio las entradas reales"
    assert all(e.get("nombre") != "INYECTADO" for e in entradas)