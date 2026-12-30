# Postmortem — el modo sombra y el techo del bucle solo-prompts

**Fecha:** 2026-11-30 · **Versión:** v0.7.1 / v0.7.2 · **Mundo:** `mundo-archivos:v1`, gimnasio2 (`--entrenar --dificil --sombra`)

## Resumen en una línea

Dos sesiones reales completas con el modo sombra, dos curvas clavadas en 7/10 y **cero demostraciones ganadas en 50 intentos** (0/32 con qwen3:8b, 0/18 con gpt-oss:20b): la hipótesis "un bucle de mejora gobernado, solo con prompts, supera el 7/10 en tareas de órdenes encadenadas" queda **falsificada** para modelos locales ≤ 20B. Este documento es la autopsia.

## El experimento

El modo sombra (v0.7.1) mete el modelo de vuelta en el bucle de pasos: cada fallo del gimnasio se reintenta con un agente paso a paso (observación → modelo → acción). Si lo resuelve, la demostración se destila y se verifica por replay mecánico antes de gastar el gimnasio. La condición de parada se pactó antes de correr: dos sesiones reales; si la curva no supera claramente el 7/10, falsificación pública y pivot.

## Datos

| Sesión | Cerebro de la sombra | Curva (6 ciclos) | Demos sombra | Fallos |
|---|---|---|---|---|
| 1 (v0.7.1) | qwen3:8b | 7, 0, 0, 7, 7, 7 | 0/32 | mismos 3 problemas (2001/2008/2009) |
| 2 (v0.7.2) | gpt-oss:20b | 7, 7, 7, 7, 7, 7 | 0/18 | idénticos |

Control adicional (`experimento_qwen_solo.py`): el mismo mecanismo paso a paso sin briefing del organismo, 0/10 en dos estilos de prompt distintos. El organismo compilado (7/10) le saca 7 puntos al modelo crudo (0/10): la compilación —memoria, veto mecánico, destilación— funciona. Lo que no funciona es cruzar el 7/10.

## Qué se descartó en el camino (y por qué era importante descartarlo)

1. **Autofreno del bucle** — descartado. La sesión 1 quemó dos ciclos con una candidata que crasheaba en el paso 0 (`int('guia')` sobre la pista) y una reflexión que atribuía acciones que jamás ocurrieron. La v0.7.2 añadió un smoke test mecánico antes del gimnasio y pasó la excepción y el código candidato a la reflexión. Sesión 2: cero crashes, reflexiones concretas citando el estado exacto. La maquinaria ya no se auto-sabota — y aun así 7/10.
2. **El briefing frena al modelo** — descartado. El control con prompt mínimo cayó igual (0/10); el briefing da disciplina exploratoria, no la quita.
3. **"Es que 8B es pequeño"** — descartado. gpt-oss:20b (entrenado para agentes, 3,6B parámetros activos) cayó 0/18 con el mismo fallo.

## El diagnóstico fino

Los tres problemas que fallan comparten anatomía: completan la etapa 1 y mueren en la etapa 2, entre el paso 19 y el 28 de 90, por "6 re-visitas a la raíz". El comportamiento que los resolvería es conocido y especificable: *en etapa 2, si todo el árbol visible está visitado, re-escanear señalando cada documento no oculto hasta que el nuevo acepte*. Seis ciclos de consejo de siete voces recibieron esa evidencia y no produjeron código que la implemente. En el problema 2001 la sombra hizo el primer movimiento "correcto" (`ENTRAR:dir12`) y murió igual: el cuello no es el primer movimiento, es sostener la estrategia de re-exploración decenas de pasos.

**Una parte del techo es del diseño del mundo, no del modelo.** El detector de 6 re-visitas (archivo congelado) castiga la re-exploración sistemática que la etapa 2 exige: volver a la raíz para cambiar de rama cuenta como re-visita. Una política artesanal con memoria propia (DFS con estado por etapa) resuelve 9/10 esquivando ese límite. Conclusión matizada: el techo real es *la síntesis de esa estrategia por parte de un modelo pequeño bajo las reglas del mundo* — los pesos del modelo son el cuello de botella, no la arquitectura del organismo.

## Veredicto (CORREGIDO el mismo día, tras auditoría externa)

- El organismo gobernado hace su trabajo: mide, archiva fallos con su porqué, se auto-diagnostica con honestidad, y desde la v0.7.2 no se auto-sabota.
- El bucle de mejora solo-prompts **no** superó el 7/10 en dos sesiones. Eso sigue siendo un dato, no una opinión.
- **La conclusión original de este postmortem era errónea.** Decía que "los pesos del modelo son el cuello de botella" y proponía un LoRA como siguiente paso. Una auditoría técnica externa verificó lo contrario: **el techo era la información que el organismo pone delante del modelo, no el modelo.** La política recibía `visitados` con semántica de episodio completo (en la etapa 2 ya contiene todo el árbol, así que un DFS no sabe por dónde ha pasado *en esta etapa*), y el contrato del consejo le decía explícitamente que era "una función SIN ESTADO". Se le negaba la memoria de trabajo y luego se le juzgaba por no tenerla.
- **Prueba verificada contra el gimnasio congelado:** una política de 7 líneas sin estado (señalar si la pista coincide; entrar al primer directorio no pisado *en esta etapa*; si no, subir) con una envoltura del organismo que añade `visitados_etapa` a la observación y se reinicia con `obs["pasos"] == 0` — hace **10/10** en las diez semillas. Es exactamente el código que qwen2.5-coder:7b ya produce cuando la observación contiene lo que la estrategia necesita.
- Matiz que sobrevive a la corrección: el "0/50" de la sombra y el "8B→20B no lo cruza" **solo** se refieren al cerebro paso a paso de la sombra; quien escribe el código (el Planificador, 7B) nunca cambió de tamaño. Y el DFS sin estado resuelve el 2004 con 88/90 pasos — margen cero; la estrategia de navegación cruzada entre etapas (política experta, 54 pasos) sigue siendo la versión robusta.

## Qué sigue (reordenado tras la corrección)

1. **v0.8 — Memoria de trabajo del organismo**: la envoltura de observación (`visitados_etapa`, `archivos_vistos`, reinicio en `pasos == 0`) en `main.py`, sin tocar archivos sellados; retirar la frase "SIN ESTADO" del contrato del consejo (estado propio legal y memoria servida en la observación no son incompatibles: son lo mismo hecho bien).
2. **Sesión 3 de confirmación**: mismo setup que la sesión 2. Hipótesis medible escrita antes de correr: si el consejo, con memoria de trabajo, no llega solo al DFS de 7 líneas en 1-2 ciclos, la hipótesis "el consejo sintetiza la estrategia si la observación la permite" cae — y entonces el LoRA vuelve a la mesa, mejor definido que nunca.
3. **Semillas reservadas**: un gimnasio3 sellado con semillas nuevas que nunca se ven al entrenar, para que ninguna cifra pública sea medida sobre el aula.
4. **Cerrar la jaula**: el veto AST extendido (introspección de frames) ya está aplicado tras la auditoría, con el PoC de fuga convertido en test; la ejecución en proceso hijo aislado queda como trabajo definitivo (v0.9), porque una lista negra AST nunca es una jaula completa.

## Nota sobre la política experta (mantenida como referencia)

La política experta de este repositorio (`experimentos/politica_experta_v2.py`, 10/10 verificado en dos vueltas) sigue siendo la versión más robusta: escaneo completo antes de señalar, anotación de cada `palabra_NNN.txt` con su ruta y navegación directa entre etapas (54 pasos en el problema más grande, frente a 88/90 del DFS con memoria de trabajo — que además no necesita estado propio en la política). **Nota v0.9.4:** no es "código aprobado por el veto AST" — usa memoria en atributos (`politica._est`), canal que el veto de v0.9 vetó para el organismo; se mantiene como **referencia humana ejecutada fuera de la jaula** (así la cargan los tests). Matiz añadido en v0.9.4: la DFS de 7 líneas con memoria de trabajo resuelve 10/10 en cuanto se corrige el typo `directorio`→`dir` que la anulaba (ver README v0.9.4); la diferencia de robustez entre ambas (54 vs hasta 67-88 pasos) sigue siendo real. Ambas respaldan la misma corrección: la estrategia era alcanzable en cuanto el organismo deja de esconderle información al modelo.

## Reproducibilidad

Sesión 1: `main.py --mundo archivos --entrenar --dificil --sombra` con v0.7.1 (sombra qwen3:8b). Sesión 2: misma orden con v0.7.2 y `MODELO_SOMBRA = "gpt-oss:20b"` en `config.py`. Control: `experimento_qwen_solo.py --todas`. Semillas, prompts y física en el código; los logs de las sesiones no se versionan.
