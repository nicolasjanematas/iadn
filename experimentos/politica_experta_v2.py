# Política experta v2 para gym2-archivos: memoria cruzada de etapas con
# detección de episodio nuevo (la misma función se reutiliza en los 10
# problemas del gimnasio: sin reset, el estado del árbol anterior envenena
# el siguiente).
#
# Estrategia:
#   - Etapa 1: escaneo DFS completo ANTES de señalar; en cada directorio se
#     anota la ruta de CADA archivo palabra_NNN.txt visible (los dos
#     objetivos, A y B, tienen esa forma y B ya existe desde el paso 1).
#   - Al cerrar el escaneo, se navega al objetivo de la orden actual y se
#     señala.
#   - Etapa 2: la pista cambia; si esa palabra fue anotada en la etapa 1,
#     navegación DIRECTA (~2*profundidad pasos) en vez de re-scan completo.
#     Así hasta el 2004 (29 dirs) cabe en los 90 pasos compartidos.

POLITICA_EXPERTA = '''\
def politica(obs):
    pista = obs["pista"]
    try:
        est = politica._est
    except AttributeError:
        est = politica._est = {"pista": None, "vistos": set(), "rutas": {},
                               "pasos": 0}
    est["pasos"] += 1
    # Episodio nuevo: la misma función se reusa en los 10 problemas. El
    # mundo recién despierto tiene solo la raíz en visitados; si yo ya
    # di más de 3 pasos, lo que veo es un mundo NUEVO: reset total.
    if (obs.get("etapa", 1) == 1 and len(obs["visitados"]) <= 1
            and est["pasos"] > 3):
        est["pista"] = None
        est["vistos"] = set()
        est["rutas"] = {}
    elif est["pista"] != pista:
        # Etapa nueva dentro del MISMO episodio: huellas propias a cero,
        # pero las rutas anotadas siguen valiendo (memoria cruzada).
        est["pista"] = pista
        est["vistos"] = set()
    aqui = obs["aqui"]
    # 1) Anotar candidatos: archivo no oculto con forma palabra_NNN.txt.
    for e in obs["entradas"]:
        if e["tipo"] != "archivo" or e["oculto"]:
            continue
        n = e["nombre"]
        if not n.endswith(".txt"):
            continue
        base = n[:-4]
        if "_" not in base:
            continue
        pal, num = base.rsplit("_", 1)
        if pal and num.isdigit():
            est["rutas"][pal] = e["ruta"]
    # 2) ¿Objetivo de la orden actual localizado? Ir y señalar.
    destino = est["rutas"].get(pista)
    if destino is not None:
        padre = destino.rsplit("/", 1)[0] if "/" in destino else "/"
        if padre == "":
            padre = "/"
        if aqui == padre:
            return "SEÑALAR:" + destino.rsplit("/", 1)[-1]
        objetivo = [] if padre == "/" else padre.split("/")
        actual = [] if aqui == "/" else aqui.split("/")
        if objetivo[:len(actual)] == actual and len(actual) < len(objetivo):
            sig = objetivo[len(actual)]
            for e in obs["entradas"]:
                if (e["tipo"] == "dir" and not e["oculto"]
                        and e["nombre"] == sig):
                    return "ENTRAR:" + sig
        return "SUBIR"
    # 3) Objetivo aún no visto: escaneo DFS con memoria propia por etapa.
    for e in obs["entradas"]:
        if e["tipo"] != "dir" or e["oculto"]:
            continue
        if e["ruta"] in est["vistos"] or e["ruta"] in obs["visitados"]:
            continue
        est["vistos"].add(e["ruta"])
        return "ENTRAR:" + e["nombre"]
    return "SUBIR"
'''
