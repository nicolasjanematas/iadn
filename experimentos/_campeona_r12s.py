def percibir(obs, estado):
    # Incrementar el contador de pasos
    estado["pasos"] = estado.get("pasos", 0) + 1
    
    # Copiar la observación original
    o = dict(obs)
    
    # Añadir el conjunto de visitados si no existe
    visitados = estado.setdefault("visitados", {0: set()})
    
    # Actualizar el conjunto de visitados con la ubicación actual
    if obs.get("aqui"):
        visitados.setdefault(obs["etapa"], set()).add(obs["aqui"])
    
    # Añadir el conjunto de visitados a la observación aumentada
    o["visitados"] = visitados
    
    return o

def politica(obs):
    etapa_actual = obs.get("etapa", 0)
    entradas = obs.get("entradas", [])
    pista = obs.get("pista", "")
    visitados = obs.get("visitados", {0: set()})
    
    # Filtrar entradas para excluir los ocultos
    entradas_no_ocultas = [e for e in entradas if not e["oculto"]]
    
    # Filtrar entradas para excluir los ya visitados
    no_visitadas = [e for e in entradas_no_ocultas if e["ruta"] not in visitados.get(etapa_actual, set())]
    
    # Filtrar entradas para obtener solo directorios
    directorios = [e for e in no_visitadas if e["tipo"] == "dir"]
    
    # Filtrar entradas para obtener solo archivos que contengan la pista
    archivos_con_pista = [e for e in entradas_no_ocultas if e["tipo"] == "archivo" and pista in e["nombre"]]
    
    # Si hay archivos con la pista, señalar el primero
    if archivos_con_pista:
        return f"SEÑALAR:{archivos_con_pista[0]['nombre']}"
    
    # Si hay directorios no visitados, entrar en el primero
    if directorios:
        return f"ENTRAR:{directorios[0]['nombre']}"
    
    # Si no hay directorios no visitados, subir
    return "SUBIR"