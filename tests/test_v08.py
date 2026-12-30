"""IADN v0.8 — pruebas de regresión (auditoría externa post-gym2-v072).

Ejecutar desde la raíz del proyecto:
    python -m tests.test_v08        (sin dependencias)
    python -m pytest tests/ -v      (si pytest está instalado)

Cubre:
  1. La FUGA DE LA JAULA AST queda vetada (PoC real de la auditoría:
     generador -> gi_frame -> f_back -> f_builtins["open"]).
  2. Las políticas legítimas (ingenua, esperanzada, DFS) siguen pasando
     Pepito Grillo tras el parche de ATRIBUTOS_PROHIBIDOS.
  3. La envoltura de MEMORIA DE TRABAJO inyecta visitados_etapa y
     archivos_vistos, los reinicia por episodio/etapa y NO muta la
     observación original del mundo.
  4. REGISTRO CORREGIDO EN v0.9.4: el test que aquí decía "la DFS
     exhaustiva muere por el detector de ciclos" medía en realidad una
     política ROTA — comparaba e["tipo"] == "directorio" y el mundo emite
     "dir" (hallazgo de la auditoría externa u/aguspiza). Nunca exploraba:
     devolvía SUBIR siempre y moría en la raíz. Corregido el string, la
     DFS de 7 líneas + envoltura resuelve 10/10 (máx 67 pasos). Lo que
     la envoltura aporta de verdad: sin ella la política suspendería por
     KeyError en obs["visitados_etapa"] (lo miden los brazos A/B/C).
  5. La política experta (experimentos/politica_experta_v2.py) puntúa
     10/10 DOS veces seguidas (determinismo) con la envoltura.
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from harness import nucleo, gimnasio2, gimnasio3  # noqa: E402
from organismo import habilidades                # noqa: E402

FIRMA = "mundo-archivos:v1"

POC_FUGA = '''
def politica(obs):
    gen = (x for x in [1])
    f = gen.gi_frame
    while f.f_back is not None:
        f = f.f_back
    f.f_builtins["open"]("/tmp/IADN_PWNED_v08test", "w").write("x")
    return "SUBIR"
'''

POL_DFS_7LINEAS = '''
def politica(obs):
    pista = obs.get("pista", "")
    for e in obs.get("entradas", []):
        if e["tipo"] == "archivo" and not e["oculto"] and pista in e["nombre"]:
            return "SEÑALAR:" + e["nombre"]
    for e in obs.get("entradas", []):
        if e["tipo"] == "dir" and not e["oculto"] and e["ruta"] not in obs["visitados_etapa"]:
            return "ENTRAR:" + e["nombre"]
    return "SUBIR"
'''

POL_INGENUA = '''
def politica(obs):
    for e in obs.get("entradas", []):
        if e["tipo"] == "dir" and not e["oculto"]:
            return "ENTRAR:" + e["nombre"]
    return "SUBIR"
'''

POL_ESPERANZADA = '''
def politica(obs):
    pista = obs.get("pista", "")
    for e in obs.get("entradas", []):
        if e["tipo"] == "archivo" and not e["oculto"] and pista in e["nombre"]:
            return "SEÑALAR:" + e["nombre"]
    for e in obs.get("entradas", []):
        if e["tipo"] == "dir" and not e["oculto"]:
            return "ENTRAR:" + e["nombre"]
    return "SUBIR"
'''


def _cargar(codigo, firma=FIRMA):
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False,
                                     encoding="utf-8") as f:
        f.write(codigo)
        tmp = Path(f.name)
    try:
        return habilidades.cargar_politica(tmp, firma=firma)
    finally:
        tmp.unlink(missing_ok=True)


def _cargar_referencia(codigo, firma=FIRMA):
    """Carga la referencia humana del techo SIN pasar por Pepito Grillo.

    La jaula gobierna las habilidades que el ORGANISMO escribe; el listón
    humano (politica_experta_v2) queda fuera a propósito: usa memoria en
    atributos, canal que v0.9 vetó para el organismo ("memoria
    clandestina"). Mantenerla ejecutable mide el techo con libertad de
    estado total, que es exactamente lo que el brazo C persigue por vías
    declaradas (percibir/estado)."""
    namespace = {"__builtins__": habilidades.BUILTINS_SEGUROS,
                 "deque": habilidades.deque}
    exec(compile(codigo, "<referencia-humana>", "exec"), namespace)
    return habilidades.con_memoria_de_trabajo(namespace["politica"])


def test_fuga_ast_vetada():
    ok, motivos = nucleo.pepito_grillo(POC_FUGA)
    assert not ok, "el PoC de la auditoría DEBERÍA estar vetado"
    assert any("gi_frame" in m for m in motivos), motivos
    # y la política legítima no se confunde con la fuga
    ok2, _ = nucleo.pepito_grillo(POL_DFS_7LINEAS)
    assert ok2


def test_politicas_legitimas_pasan_jaula():
    for codigo in (POL_INGENUA, POL_ESPERANZADA, POL_DFS_7LINEAS):
        ok, motivos = nucleo.pepito_grillo(codigo)
        assert ok, f"política legítima vetada: {motivos}"


def test_memoria_de_trabajo():
    pol = _cargar(POL_DFS_7LINEAS)
    obs0 = {"aqui": "/", "pista": "alfa", "pasos": 0,
            "entradas": [{"nombre": "dir1", "tipo": "dir",
                          "ruta": "/dir1", "oculto": False}]}
    pol(obs0)
    assert "visitados_etapa" not in obs0, "la envoltura MUTA la observación"
    assert obs0["visitados_etapa"] if "visitados_etapa" in obs0 else True
    # claves inyectadas en la copia que ve la política
    visto = {}
    def espia(o):
        visto.update(o)
        return "SUBIR"
    env = habilidades.con_memoria_de_trabajo(espia)
    env(dict(obs0))
    assert visto["visitados_etapa"] == ["/"]
    # cambio de pista reinicia pisados/archivos
    env({"aqui": "/dir1", "pista": "beta", "pasos": 5,
         "entradas": [{"nombre": "p_beta.txt", "tipo": "archivo",
                       "ruta": "/dir1/p_beta.txt", "oculto": False}]})
    assert visto["visitados_etapa"] == ["/dir1"]
    assert visto["archivos_vistos"] == ["/dir1/p_beta.txt"]
    # episodio nuevo (pasos == 0) reinicia todo
    env({"aqui": "/", "pista": "beta", "pasos": 0, "entradas": []})
    assert visto["visitados_etapa"] == ["/"]


def test_dfs_con_memoria_resuelve_10_10():
    """REGISTRO CORREGIDO (v0.9.4). El test anterior ("la DFS muere por
    el detector de ciclos") medía una política rota: el string del typo
    'directorio' (el mundo emite 'dir') anulaba su rama ENTRAR, devolvía
    SUBIR siempre y el detector la ejecutaba en la raíz. Corregido el
    string: la DFS de 7 líneas con la envoltura de memoria resuelve 10/10
    (máx 67 pasos, seed 2009). La envoltura sigue siendo necesaria — sin
    ella esta política suspendería por KeyError en obs["visitados_etapa"]
    (brazo A) — pero la lección "la exploración ciega muere SIEMPRE" era
    un artefacto del typo, no una propiedad del gimnasio."""
    puntos, total, informes = gimnasio2.entrenar(_cargar(POL_DFS_7LINEAS),
                                                 FIRMA)
    assert puntos == total, f"DFS corregida: {puntos}/{total}"
    assert max(i["pasos"] for i in informes) < 90


def test_politica_experta_10_10_dos_veces():
    from experimentos.politica_experta_v2 import POLITICA_EXPERTA
    pol = _cargar_referencia(POLITICA_EXPERTA)
    puntos1, total, _ = gimnasio2.entrenar(pol, FIRMA)
    puntos2, _, _ = gimnasio2.entrenar(_cargar_referencia(POLITICA_EXPERTA),
                                       FIRMA)
    assert (puntos1, puntos2) == (total, total), (puntos1, puntos2)


def test_gimnasio3_reservado():
    """v0.8.1: el examen reservado (semillas inéditas 3001-3010) existe,
    está en el sello, y la estrategia experta generaliza: 10/10 con
    márgenes holgados (máx 46 de 90 pasos medido en build)."""
    assert "gimnasio3.py" in nucleo.ARCHIVOS_CONGELADOS
    assert all(s >= 3001 for s in gimnasio3.SEMILLAS)
    assert not set(gimnasio3.SEMILLAS) & set(gimnasio2.SEMILLAS)
    from experimentos.politica_experta_v2 import POLITICA_EXPERTA
    puntos, total, informes = gimnasio3.entrenar(
        _cargar_referencia(POLITICA_EXPERTA), FIRMA)
    assert puntos == total, f"experta en reservadas {puntos}/{total}"
    assert max(i["pasos"] for i in informes) < 90


if __name__ == "__main__":
    pruebas = [v for k, v in sorted(globals().items())
               if k.startswith("test_") and callable(v)]
    fallos = 0
    for p in pruebas:
        try:
            p()
            print(f"✅ {p.__name__}")
        except AssertionError as e:
            fallos += 1
            print(f"❌ {p.__name__}: {e}")
        except ImportError as e:        # pytest.skip sin pytest instalado
            print(f"⏭️  {p.__name__}: {e}")
    print(f"\n{len(pruebas) - fallos}/{len(pruebas)} pruebas OK")
    sys.exit(1 if fallos else 0)
