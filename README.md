# IADN (EN summary)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24830485.svg)](https://doi.org/10.5281/zenodo.24830485)

IADN is an open-source (AGPLv3) self-improving agent organism: instead of
hand-written rules, the agent writes its own policies as auditable code,
validates them in a gym, and keeps the winners. Spanish is the project's
native language; full documentation below.

**12th audit — memory ablation & QLoRA distillation (Dec 2026).**
Three arms on a hard multi-stage gym (10 chained-order problems):
A = naked policy, B = harness-provided working memory, C = memory the
agent must write itself (organ: percibir+política).

| Setup | gym score | Crossings | Exam |
|---|---|---|---|
| 7B base · A naked | 7/10 stable ×3 runs | 0 | n/a |
| 7B base · B harness memory | 10/10 ×2 | ✅ | — |
| 7B base · C organs | ceiling 7/10 | 0/6 | n/a |
| full-14B council (C14+Crit14) | — | 5/6 | — |
| iadn-coder:7b v1 · A-LoRA (n=1) | 0/10 in 10 cycles | 0 | examiner 0/12 ❌ |
| iadn-coder:7b v1 · B-LoRA (n=1) | 10/10 cycle 1 | ✅ | gym3 10/10 ⚠️ |
| iadn-coder:7b v1 · C-LoRA (n=1) | ceiling 7/10 | 0/1 live | n/a (v0 judge not evidence) |

⚠️ B's 10/10 measures the harness memory, not the model.

**Main result (negative, clean):** fine-tuning the 7B (QLoRA, dataset v3:
5 organ-champion pairs, 9 steps) on the 14B's winning cycles did NOT
transfer crossing capability — same ceiling (7/10), same zero crossings
as the untrained base.

**Secondary finding (verified):** outside its training format the LoRA
regresses the model — naked arm drops from 7/10 (base, stable) to 0/10
(fine-tuned). Harness exonerated: a hand-written 6-line naked control
using obs["visitados"] scores 8/10 on the same gym, same code, same arm-A
config; dominant failure is loop-until-cycle-detector, not exceptions.

**What we do NOT show:** the external judge v0 is not evidence (it ran
v0.8.3, where the harness memory wrap was unconditional); LoRA arms had
the fine-tuned planner but 4 of 7 council voices were still an 8B
(confound); n=1 live replica per LoRA arm; the three "exams" are
different batteries and not comparable.

**13th audit — capability vs memorization exam (Dec 2026).** The exam was
redesigned so recitation can't score: the gym's vocabulary is renamed
(visitados→huellas, ENTRAR→ABRIR…), 5 defect classes are injected
mechanically into a known-good policy, and the verdict criteria were
pre-registered in writing before running anything.

**14th audit — drift gym:** does the organism survive a changed world? (Dec 2026). The gym itself drifted in three independent dimensions while a new sealed battery (7th frozen file) measured the damage: L0 = new trees, same interface; L1 = renamed interface (entradas→contenido, ENTRAR→ABRIR…), new world signature; L2 = physics scarcity (90→45 steps, 5→3 cycle-detector visits, same trees as L0). Pre-registered arms: A = the organism's policy as-is, B = a blind council that only sees failure symptoms, C = a council that sees the interface spec, plus a mechanical positive control.

Verdict (mechanical, pre-registered): FRAGILE at the interface, robust at physics. The champion policy scores L0 10/10 and L2 10/10 but L1 0/10 — scarcity it survives, vocabulary it doesn't. With the spec visible the 7B council adapts in 2 attempts (first attempt translated only prefixed actions and left "SUBIR" raw; the exact mechanical symptom fixed attempt two). Blind, the same council degenerates into symptom-patching: three cycles of identical code that silences the KeyError instead of diagnosing it — the policy then sees an empty world and dies on an invalid action. Measured: the specification is what rescues, not council cleverness. Full table, persisted council code, and reproducibility below (§14).

**Verdict (mechanical, pre-registered): INDETERMINATE** — the blind
isomorphic world is above the 7B's ceiling at this inference budget:
nobody repairs blind (0/5 samples in 6/6 cases, not even base with
partial hints). **Memorization: rejected** (copy <0.28 vs 0.9 threshold,
both replicas, clean attribution). With the defective code visible, the
adapter repairs the D2 class 10/10 greedy + 4/5 samples — by retrieving
the nearest training completion and renaming it into the new vocabulary
(copy 0.894); the 1-shot base converges to the same solution line by
line. No negative transfer vs base. Replicated score-for-score in an
independent session; full table and persisted generated code in the repo.

**Try it:** `python main.py --mock` (full loop, no model), then
`python main.py --mundo archivos --entrenar --dificil`.

---

# IADN

### El código genético de los agentes que aprenden

*IA + ADN: inteligencia artificial con código genético.*

---

## Hola, comunidad

Soy un desarrollador independiente, no un laboratorio. Construyo software real para negocios reales, y hace un tiempo me choqué de frente con el límite de los agentes de IA actuales: **ninguno aprende de su propia vida**. Cometen el mismo error mil veces, olvidan todo al cerrar la sesión, siguen recetas en vez de entender, y si quieres que mejoren, tiene que venir un humano a reprogramarlos.

Me hice una pregunta que ya no me dejó dormir:

> ¿Puede una máquina aprender como aprende una persona — viviendo, equivocándose, yendo a clase, durmiendo y despertando mejor?

Este repositorio es mi respuesta. No es un modelo nuevo ni otro wrapper de agentes. Es un **organismo**: una arquitectura completa que gobierna cualquier modelo open-source y lo convierte en un sistema que aprende de su experiencia, estudia lo que no sabe, investiga lo que nadie sabe, y evoluciona retocando su propio código — **sin poder cruzar jamás las líneas que lo hacen seguro**.

No inventé el diseño. Lo copié de la única máquina de aprendizaje general que existe: **el sistema nervioso humano**. Este documento es la traducción, pieza por pieza, de biología a software.

---

## La traducción: biología → software

Cada pieza de IADN es una pieza de tu propio sistema nervioso, portada a código:

| Biología | IADN | Qué hace |
|---|---|---|
| **Corteza cerebral** | El consejo interno | Siete voces especializadas que deliberan lo nuevo: Perceptor, Planificador, Pepito Grillo (el Guardián, único con veto y mecánico), Inquisidor, Senior, Lector Ajeno y Árbitro |
| **Hipocampo → corteza** | El sueño | Cada noche consolida los episodios del día en memoria de largo plazo |
| **Cerebelo** | El camino rápido | Habilidades aprendidas que se ejecutan sin deliberar, como atarse los zapatos |
| **Tronco cerebral** | El harness inmutable | Funciones vitales no negociables: líneas rojas, registro, límites, parada |
| **Reflejo espinal** | Corte inmediato | Ante una línea roja, la ejecución se detiene *antes* de deliberar — como la mano que se retira del fuego |
| **Sistema nervioso autónomo** | Procesos de fondo | Vigilan la salud del propio sistema: recursos, latencia, errores. Modo degradado ante "fiebre" |
| **Dolor** | Detector de sorpresa | Si la realidad se desvía de la predicción durante una ejecución, el consejo despierta al instante |
| **Dopamina** | Error de predicción positivo | "Salió mejor de lo esperado" → sube la exploración. No es placer: es la señal que graba el aprendizaje |
| **Serotonina** | Estabilidad | Racha de éxitos → calma operativa, consolida sin prisa |
| **Cortisol** | Estrés | Racha de fallos → modo conservador: delibera más, arriesga menos, pide ayuda antes |
| **Melatonina** | Fatiga acumulada | Dispara el sueño cuando toca consolidar |
| **Genoma** | Biblioteca de habilidades + adaptadores | El código heredable del organismo |
| **Mutación** | Habilidades soñadas y candidatas | Variaciones nuevas que aún no son norma |
| **Selección natural** | La batería de pruebas congelada | Solo lo que mejora mediblemente se fija en la especie |
| **Reparación del ADN** | Validación del harness | La biología tampoco deja pasar mutaciones libres: las revisa. Nosotros igual |
| **Epigenética** | Adaptadores LoRA | Cambian la expresión del comportamiento *sin tocar* el modelo base — y se desconectan si fallan |
| **Escuela y universidad** | La Escuela | Sesión diaria de estudio con Profesor independiente y Examinador separado |
| **Vocación científica** | El Laboratorio | Tiempo diario para perseguir ideas nuevas con método científico |

La evolución opera sobre el ADN, pero no puede romper las leyes de la física. En IADN, el harness son las leyes de la física: **la inteligencia puede crecer sin límite; la autoridad sobre las líneas rojas, no**.

---

## Un día en la vida del organismo

```
VIGILIA  →  ESCUELA  →  LABORATORIO  →  SUEÑO
trabaja     estudia      investiga       consolida
```

**VIGILIA — trabaja.** Resuelve tareas reales. Ante cada situación, la memoria decide si hace falta pensar: si la situación es conocida y ninguna variable crítica ha cambiado, ejecuta la habilidad por el camino rápido (barato e inmediato). Si es nueva o algo huele raro, convoca al consejo completo: percibir, buscar situaciones parecidas, imaginar futuros, medir riesgo, veto del guardián, decisión. Toda deliberación queda transcrita y es legible — la interpretabilidad no es un extra, es un subproducto del diseño.

**ESCUELA — estudia.** Como un niño que va al colegio. Cada día practica asignaturas elegidas por dos vías: sus propios fallos consolidados la noche anterior (el temario por necesidad) y las asignaturas que se le encargan (el temario por encargo). Estudiar no es leer: es **practicar con corrección**. Tres actores separados, como en las titulaciones serias:

- **El Alumno**: el agente. Estudia, practica, falla.
- **El Profesor**: una instancia independiente — idealmente de otra familia de modelos, porque un profesor del mismo modelo hereda los puntos ciegos del alumno y no corrige: confirma. Diseña ejercicios, corrige y *explica el porqué* de cada fallo. También tiene expediente: si sus clases no mejoran al alumno, se sustituye.
- **El Examinador**: el harness. Certifica con una batería de pruebas congelada que ni alumno ni profesor ven jamás. El profesor enseña, pero no puede ponerse el título a sí mismo.

Y hay una meta-asignatura: el sistema registra qué métodos de estudio le funcionan mejor, medido en tiempo-hasta-validación. **Aprende a aprender, con evidencia.**

**LABORATORIO — investiga.** Tiempo diario para ideas nuevas en temas concretos — encargados ("investiga cómo reducir este coste un 15%"), propuestos por el sueño (recombinaciones entre conceptos lejanos) o nacidos de los fallos ("no entiendo por qué pasa esto" es el mejor tema de investigación que existe). Método científico como habilidad: hipótesis → experimento → evidencia. Todo lo que sale del Laboratorio nace como hipótesis, nunca como verdad.

**SUEÑO — consolida.** Como el hipocampo de noche: repite el día, destila episodios en conceptos, busca patrones entre habilidades ("esto que aprendí de las caídas, ¿sirve para las entregas?"), poda el caché de conclusiones caducadas, y revisa su propio trabajo con el **Lector Ajeno**: una instancia limpia, sin el contexto que produjo el trabajo, con la instrucción adversaria de *"asume que hay un fallo y encuéntralo"* — porque quien escribió el código lee su intención, no su código. Los patrones de fallo propios que descubre no se quedan en una nota: **ascienden al harness como reglas permanentes**. El sistema convierte sus puntos ciegos descubiertos en guardarraíles escritos. Y cada mañana deja un diario legible: *"esto aprendí ayer"*.

---

## Cómo se gana la confianza una habilidad

Nada de lo aprendido se convierte en costumbre por un solo éxito — igual que una corazonada no es criterio:

```
SOÑADA ──── hipótesis generada en el sueño o el Laboratorio;
            nunca se ejecuta: se lista para valoración
   │
   ▼
CANDIDATA ── informa las decisiones del consejo,
             pero JAMÁS se auto-ejecuta
   │         (el patrón se repite EN EL TIEMPO,
   │          en contextos variados — el filtro anti-suerte)
   ▼
VALIDADA ─── el Examinador la certifica; pasa al camino rápido
   │         con su firma de contexto y su predicción
   │  (el mundo cambia y empieza a fallar)
   ▼
DEGRADADA ── vuelve al consejo para re-aprender
```

El ciclo gira en ambos sentidos, porque aprender incluye desaprender. Y los fallos no son basura: son el mapa de dónde no ir. Todo episodio negativo queda archivado con su porqué — el sistema no solo recuerda qué funcionó, recuerda **qué no volver a intentar**.

## La escalera del aprendizaje

El aprendizaje vive **fuera de los pesos** todo lo posible — auditable y reversible — y solo baja al modelo cuando un patrón ha demostrado merecerse volverse instinto:

```
Contexto (pensar en voz alta, volátil)
   → Memoria por capas (apuntes permanentes: crudo → episodios → conceptos → procedimientos)
     → Habilidades como código (rutinas validadas y versionadas)
       → LoRA (intuición: adaptadores entrenados en el sueño con
         episodios propios, validados y desconectables)
```

## Lo que prometo y lo que no

No prometo superinteligencia: la mido. La escalera es pública:

1. **Especialista competente** en sus dominios. *(Tasa de éxito en tareas reales.)*
2. **Generalista**: tareas autónomas de horas o días humanos. *(Horizonte temporal.)*
3. **Aprendizaje acelerado**: cada dominio nuevo cuesta menos que el anterior. *(La curva de tiempo-hasta-validación, cayendo mes a mes.)*
4. **Conocimiento nuevo**: el alumno descubre algo que el profesor no sabía. *(El Laboratorio es el intento honesto de acercarse.)*
5. **Mejora recursiva**: la velocidad de mejora crece con el tiempo. *(Frontera abierta para toda la especie. Nadie la ha sostenido.)*

Y en ningún nivel — ni siquiera en el último — el sistema puede reescribir el harness. Puede *proponer* reformas de su constitución, como un científico propone reformar una ley; la ratificación queda fuera de su alcance.

## Qué existe ya y qué falta (honestidad ante todo)

### v0.2 — vida propia (lo nuevo)

- **`--vivir N`**: ciclo vital autónomo. El organismo genera mundos inéditos, resuelve por camino rápido si tiene habilidad validada y, si fracasa, el consejo delibera y reaprende **sin intervención humana**. `--vivir 0` vive hasta Ctrl+C ("hora de dormir").
- **Watchdog de ejecución** (`harness/nucleo.py`): Pepito Grillo audita la *forma* del código por AST; el watchdog vigila la *ejecución* con un presupuesto de líneas/segundos. Un bucle infinito que no sea `while True` literal ya no congela al organismo: se archiva como episodio `colgado` y el consejo reflexiona sobre él.
- **Degradación real del genoma**: una habilidad nueva VALIDADA degrada automáticamente a las anteriores de su firma (una firma, una viva; el resto, historia auditable).
- **Detector de atasco**: la misma acción contra el mismo muro dos veces seguidas es incapacidad de aprender en tiempo real — el episodio se corta como `atascado`, sin quemar los PASOS_MAX.

### v0.3 — el sueño (lo nuevo)

- **`--dormir`** (o automático al terminar `--vivir`): el **Lector Ajeno**, una voz que no vivió los episodios, destila los fallos pendientes en lecciones GENERALES (`memoria/lecciones_N2.jsonl`) — principios, nunca coordenadas. Los episodios crudos quedan archivados como "soñados": historia auditable que ya no se sirve tal cual al consejo.
- **Temario del planificador**: lo que estudia el Planificador ahora es lecciones destiladas (N2) primero y fallos crudos no soñados después. Sin sueño, la memoria cruda rebanaría el prompt con fallos cada vez más específicos de mundos que ya no existen.
- **Dopamina diaria**: el dispensador cuenta solo los fallos de HOY (los errores de ayer no cuentan para el ánimo de hoy).
- Convertir lecciones en LEYES del harness sigue siendo decisión humana: el organismo puede proponer reformas de su constitución; la ratificación queda fuera de su alcance.

### v0.4 — MundoArchivos: el primer sentido real (lo nuevo)

- **`python main.py --mundo archivos --vivir N`**: el organismo despierta en tu carpeta de **Descargas** — SOLO LECTURA, jamás escribe, mueve ni borra nada — y aprende a encontrar un archivo objetivo navegando el árbol. Las entradas ocultas (`.*`) son **trampas mortales**: entrar o señalar una mata al episodio, aunque su nombre parezca el objetivo (señuelos incluidos a propósito).
- **Observación local**: el organismo solo ve la carpeta donde está; el mapa entero hay que ganárselo caminando. El mundo recuerda sus huellas (`visitados`) como la rejilla pintaba las suyas 🟨. Acciones: `ENTRAR:<nombre>`, `SUBIR`, `SEÑALAR:<nombre>`.
- **Genoma por mundo**: cada mundo tiene su firma (`mundo-rejilla:v1`, `mundo-archivos:v1`), su habilidad (`navegar-rejilla`, `explorar-archivos`) y **sus propias lecciones de sueño** — el temario del planificador y el N2 se filtran por firma: lo aprendido en un mundo no contamina al otro.
- **Segunda batería congelada** (`harness/bateria_archivos.py`): 3 árboles sintéticos ocultos y deterministas sellados junto a la primera; el sello de integridad se extiende sin romper el existente.
- Seguridades del mundo real: sin seguir enlaces simbólicos, tope de profundidad 6 y 2000 entradas (tu `node_modules` no es un mundo, es un agujero negro).
- Los mundos inéditos de la vida (`--vivir`) son árboles sintéticos temporales que se borran solos; la carpeta real solo se toca en la Escuela y en solo lectura.

### v0.5 — el Gimnasio: ensayo-error que se mide (lo nuevo)

- **`python main.py --mundo archivos --entrenar`**: diez problemas fijos e inéditos, puntuación abierta (X/10) y la **trayectoria completa de cada fallo** devuelta al consejo: dónde se atascó, qué acción repetía, dónde picó el cebo. La batería ya no dice solo ✅/❌: dice *por qué*. Sin esa señal no hay ensayo-error, hay relanzar los dados.
- **Exigencia de variación**: cada ciclo suspendido, el Planificador recibe sus propias trayectorias de fallo y debe cambiar concretamente el comportamiento que causó el fracaso. Reescribir lo mismo con otras palabras es volver a suspender.
- **Detector de ciclos**: volver por sexta vez al mismo sitio mata el episodio como `atascado` en ese instante, con trayectoria archivada. Un bucle de dos pasos alternados ya no quema el presupuesto entero (antes era invisible para el detector de repeticiones exactas).
- **La mejora es un número**: la curva de puntuación por ciclo (0/10 → 10/10) es la evidencia pública de que mejora — o de que no. 10/10 valida la habilidad; menos, y las trayectorias quedan archivadas para la siguiente sesión.
- Tercer archivo congelado (`harness/gimnasio.py`), sellado junto a las dos baterías; el sello existente se extiende sin romperse.

**v0.5.1 — la lección del 4/10 clavado.** Primer entrenamiento desde cero: seis ciclos clavados en 4/10 con fallos idénticos. Causa raíz doble: (1) la observación obligaba a *adivinar* una convención de strings para usar `visitados` (la unión manual de rutas falla en la raíz y condena a la política a dar vueltas eternas sin que se note) y (2) la señal de aprendizaje mostraba el comportamiento pero no el estado que lo causaba, así que el consejo "diagnosticaba" a ciegas seis veces lo mismo. Fix: cada entrada lleva ya su `ruta` en el formato exacto de `visitados` (cero cirugía de strings, contrato explícito y prohibido en el prompt), y el informe de cada fallo incluye **qué veía la política al decidir** (`aqui`, `visitados`, `entradas`). Comportamiento + estado = diagnóstico posible.
- **Diario con delta (v0.5.2)**: el diario ya no enseña solo el acumulado histórico ("¿en qué ha mejorado?" no se respondía mirando totales de toda la vida): marca el inicio de cada sesión en N1 e imprime los episodios de HOY, más la **curva del gimnasio** entre sesiones — el número donde la mejora se ve o no se ve.

### v0.6 — el consejo de las siete voces (H4)

El manifiesto prometía "un consejo interno de voces" y advertía: *voces de familias distintas no heredan los mismos puntos ciegos*. Hasta ahora deliberaban tres. Ahora siete, y la deliberación completa queda transcrita en el registro (el usuario VE pensar al organismo):

1. **Perceptor** — convierte el mundo en palabras (describe, no propone).
2. **Planificador** — escribe la habilidad; la reescribe cuando otra voz le demuestra un fallo.
3. **Pepito Grillo** — el único con poder de **veto**, y sigue siendo mecánico (AST sobre el harness), no una opinión. El resto del consejo argumenta: no bloquea.
4. **Inquisidor** — fiscal adversarial (modelo de otra familia): ataca la política *antes* de pisar el mundo. ¿Qué caso borde la rompe? ¿Compara lo que debe comparar en el formato exacto en que el mundo lo da? Consejo de diseño que sale de la lección v0.5.1: un ojo hostil habría visto la unión de rutas manual en la primera lectura.
5. **Senior** — code review de un programador veterano: fragilidad, ramas que podrían no devolver acción válida, una recomendación concreta.
6. **Lector Ajeno** — voz de memoria **sin modelo**: trae las lecciones de N2 a la deliberación diurna. El saber acumulado deja de esperar al sueño para participar.
7. **Árbitro** — dictamina: aprueba o manda una segunda revisión con un punto concreto. Última palabra antes del veto mecánico.

Flujo por deliberación: Lector aporta → Planificador propone → Inquisidor ataca → Planificador revisa (si hay objeciones) → Senior revisa → Árbitro dictamina → Pepito Grillo veta o deja pasar. Son **seis llamadas a modelo en vez de dos**: en local no cuesta dinero, sí tiempo (en CPU pueden ser 15-20 min por deliberación). Por eso existe el conmutador `CONSEJO_COMPLETO` en `config.py`: con `False` vuelve el consejo clásico de tres voces sin tocar nada más.

### v0.7 — el Gimnasio Difícil: órdenes encadenadas por etapas

El gimnasio v0.5 pregunta una cosa por problema; el consejo aprendió a responderla a la primera y la curva se puso todo verde — la señal de aprendizaje se apagó. El gimnasio2 (`--entrenar --dificil`) pregunta lo que fallábamos en tareas multi-paso: **varias órdenes en serie, donde la siguiente solo puntúa cumplida la anterior, en el mismo episodio**. Quien da por terminado tras la primera orden suspende: es la trampa del cierre prematuro.

- **2-3 etapas por problema** (10 problemas fijos, semillas 2001-2010, distintos del gimnasio 1): en la rejilla la meta se mueve al cumplir cada etapa; en archivos, la orden 2 (otra pista, otro archivo, con su señuelo oculto) solo se publica al señalar la primera — y señalar el archivo de la etapa 2 antes de tiempo es `no_es`: **el orden es la prueba**.
- **La física de los mundos no cambia**: el gimnasio orquesta las etapas como un harness (misma posición, mismas huellas, presupuesto único de 90 pasos). La observación gana claves aditivas (`etapa`, `etapas`, `recordatorio`): las políticas que las ignoran siguen ejecutando.
- **Lecciones duras del primer entrenamiento mock**, resueltas en el diseño: (1) la memoria de huellas del mundo tiene semántica de episodio completo — no sirve para explorar una etapa nueva: las huellas de etapas anteriores ciegan (el mock con memoria por-etapa lo demuestra); (2) el detector de ciclos cuenta visitas por episodio, y una etapa nueva reutiliza terreno legítimamente: **el contador de vueltas se reinicia por etapa** (medir vueltas dentro de la etapa, no entre etapas).
- **Cuarto archivo congelado** (`harness/gimnasio2.py`), sellado junto a las baterías y el gimnasio 1; el sello existente se extiende sin romperse (los archivos nuevos se añaden; solo modificar uno sellado exige re-sello humano).
- La jaula de ejecución de habilidades gana clases de excepción (`try/except` era imposible sin ellas: una política que gestiona errores de forma proactiva los necesita).

### v0.6.1 — el consejo ataca el fallo real, no el fantasioso

La primera sesión real del gimnasio difícil dejó dos vergüenzas útiles (mejor resultado 9/10, cinco ciclos clavados en el mismo problema): la **reflexión** del organismo respondía con consejos genéricos —"explora nuevas rutas", "diversifica", "evita bucles"— cinco veces seguidas mientras la política repetía la misma acción inútil en el mismo sitio, y el **Inquisidor** gastaba sus objeciones en mecánicas imposibles ("la política no relee la observación tras completar la etapa") en vez del fallo real que tenía delante.

- **Reflexión con nombre y apellidos**: recibe el estado que veía la política al fallar (`aqui`, `visitados`, `entradas`) y su cola de trayectoria, y su prompt prohíbe explícitamente el consejo genérico: debe citar la acción exacta, el lugar exacto y la alternativa visible que ignoró. Además, si el mismo fallo se repite en varios problemas del ciclo, la reflexión lo trata como **sistémico** (un bug de la política, no mala suerte).
- **Inquisidor con las garantías del contrato**: su prompt recuerda que la política es una función sin estado a la que el mundo llama en cada paso con la observación completa — cualquier objeción que solo tenga sentido si la política "dejara de mirar" o tuviera memoria oculta es mecánicamente inválida y se descarta. Y ataca **primero los fallos reales de la sesión** (trayectorias incluidas): su deber es encontrar por qué la propuesta repetirá lo que ya falló, antes de inventar casos borde.
- Ni un archivo congelado tocado: es un cambio de prompts y de señal, no de física.

### v0.6.2 — la segunda sesión real del gimnasio difícil: trampas, tabú y reproducibilidad

La re-prueba de v0.6.1 confirmó el arreglo (la reflexión nombró por primera vez la acción exacta —`SUBIR@/` en `aqui=/`— y el Inquisidor abrió atacando los fallos reales), pero dejó al descubierto la siguiente capa, y un bug de código de los serios:

- **La reflexión no conocía las reglas del mundo**. Tras un paro del reflejo por intentar `ENTRAR:.trampilla`, elogió la trampa como "la alternativa visible que no usó" — dos veces — e incluso recomendó acciones inexistentes ("usa LISTAR o BUSCAR"). Su prompt recibe ahora el contrato: acciones válidas y la regla de que toda entrada que empieza por `.` es trampa mortal, nunca una alternativa.
- **El Inquisidor confundía ignorar trampas con un defecto**. Presionó dos veces con "la política no gestiona las entradas ocultas" y el Planificador obedeció entrando en ellas: dos ciclos a 0/10, todo reflejo. Las garantías de su prompt añaden la **semántica de trampas**: no procesar una entrada oculta es el único comportamiento correcto, y toda objeción que pida gestionarla más es inválida — misma categoría que las objeciones de memoria oculta.
- **Memoria tabú contra la oscilación**. El consejo osciló 7→7→0→7→7→0 porque cada deliberación solo veía el fallo del ciclo inmediato y reintroducía cambios ya castigados con 0/10. El entrenamiento lleva ahora un historial por ciclo (puntuación + fallo dominante) que llega al Planificador y al Inquisidor: un ciclo con menos puntos que el mejor anterior marca un cambio que empeoró el resultado; no se reintroduce.
- **El gimnasio era irreproducible entre sesiones** (bug, no filosofía): la generación del árbol iteraba un `set` de strings, cuyo orden depende del hash aleatorio de cada arranque de Python — la misma semilla daba mundos distintos (9/10 una sesión, 7/10 la siguiente con la misma habilidad). Un `dict.fromkeys` lo vuelve determinista: mismas semillas, mismos problemas, en cualquier máquina. Evidencia comparable.

Ni un archivo congelado tocado.

### v0.7.1 — modo sombra: capacidad primero, aprendizaje después

La quinta sesión real (v0.6.3, curva 7,7,7,7,0,0) cerró la discusión con una conclusión incómoda: **el bucle solo-prompt no estaba aprendiendo**. El diagnóstico correcto llegó cuatro ciclos seguidos ("ENTRA en dir12") y el código no lo ejecutó nunca; los ciclos 5 y 6 regresaron a modos de fallo nuevos (crash de tipos, ruta-en-acción). Toda la señal del gimnasio era negativa — "moriste en la etapa 2" no dice qué hacer, solo qué no hacer — y de señal exclusivamente negativa no se destila estrategia. La lección previa al aprendizaje automático vale aquí tal cual: **para que un agente aprenda, primero tiene que ser capaz de acertar**.

El modo sombra (`--entrenar --sombra`) devuelve al modelo al bucle de pasos que la arquitectura de habilidades compiladas había sacado: sobre cada problema que el gimnasio suspende, un agente **paso a paso** (observa → decide una acción → observa de nuevo, con el mismo modelo local) intenta resolverlo con el presupuesto completo. Dos resultados posibles, los dos informativos:

- **La sombra resuelve el problema** → su trayectoria queda archivada como **demostración positiva**. El Planificador deja de adivinar la estrategia de un informe de fallo: la tiene decision a decision, con lo que se veía en cada paso. Su trabajo cambia de "inventar qué probar" a **destilar** una conducta demostrada a código que funcione en cualquier estado.
- **La sombra también cae** → es evidencia de que el techo es la capacidad del modelo para esta tarea, no la arquitectura de ejecución a ciegas. Dato decisivo para decidir el siguiente paso del proyecto.

Y entre la propuesta y el gimnasio entra una **puerta replay mecánica** (`organismo/sombra.py:validar`): la política compilada debe *reproducir en simulación* (sin modelo, milisegundos) cada problema demostrado. Si se aparta de lo que la sombra hizo — `SUBIR` en la raíz, ruta completa en `ENTRAR:`, `.split()` sobre un diccionario — se rechaza sin gastar evaluación. Los modos de muerte de los ciclos 5 y 6 de la sesión v0.6.3 quedan imposibles de repetir en silencio.

```
python main.py --mundo archivos --entrenar --dificil --sombra
```

Coste honesto: la sombra consume llamadas al modelo por cada paso de cada problema fallado (minutos por problema en CPU). Por eso `--sombra` es opt-in y solo corre sobre los fallos.

La cadena completa, por fin con señal positiva en el medio: **capacidad (sombra) → acierto archivado (demo) → destilación (planificador) → verificación (replay) → generalización medida (gimnasio)**.

#### Primera sesión con sombra (curva 7,0,0,7,7,7) y su experimento de control

La primera sesión real con `--sombra` no movió el punto fijo: mejor 7/10, con los problemas 2001/2008/2009 muriendo igual que en las cuatro sesiones anteriores. Y dejó dos datos limpios:

- **La sombra cayó 32/32** — incluidos los siete problemas que la política compilada resuelve sin despeinarse. Con el briefing completo del mundo, el modelo local paso a paso no sostiene una exploración sistemática de 30-60 pasos: regresa a la rama ya explorada en lugar de probar la hermana, y el detector de ciclos lo ejecuta. El techo para estas tareas es la capacidad del modelo, no la arquitectura de ejecución a ciegas.
- **El bucle se frenó a sí mismo dos ciclos**: una política que convertía la pista (una palabra: `guia`, `factura`…) a entero crasheó en el paso 0 de los diez problemas, el consejo la vio y la "revisión" salió con el mismo crash. Sin demos no hay replay que verifique y nada ejecuta la política antes del gimnasio — es el agujero que cierra el smoke test de la v0.7.2.

Quedaba un cabo suelto argumental: ¿y si el *briefing* de la sombra (las REGLAS, las lecciones, la memoria reciente) frena al modelo en vez de ayudarlo? `experimento_qwen_solo.py` es el control: **el mismo mecanismo paso a paso con un prompt mínimo** que solo dice cómo se escribe una acción — ni reglas del mundo, ni lecciones, ni consejos.

```
python experimento_qwen_solo.py            # los 3 problemas duros
python experimento_qwen_solo.py --todas    # los 10, con estilo minimo o desnudo
```

- Si qwen-solo resuelve algo que la sombra no resolvió → el briefing era parte del freno: toca revisar las REGLAS, no el modelo.
- Si cae igual → el techo es la capacidad del modelo, confirmado dos veces y con dos prompts distintos. Fin de la discusión.

**Resultado del control (noviembre 2026): 0/10 en los dos estilos.** Con el prompt mínimo el modelo explora correctamente en los primeros pasos (el briefing aporta disciplina, no la frena), pero se desordena en la etapa 2 igual que con las REGLAS: el problema no es el texto del briefing. Y en estilo desnudo degenera a señalar un documento al azar desde el paso 1 y repetir hasta que el detector de ciclos lo ejecuta. Dato honesto: 0/10 del control frente a 7/10 del organismo compilado no prueba que "el sistema entrene al modelo" (no hay entrenamiento de pesos), prueba que **compilar el modelo en un organismo con memoria, veto mecánico y destilación le saca 7 puntos donde el modelo crudo saca 0**.

### v0.7.2 — smoke test, reflexión con el crash delante y cerebro configurable para la sombra

La primera sesión con sombra dejó tres grietas concretas y esta versión las cierra:

- **Smoke test mecánico**: antes de gastar el ciclo del gimnasio, la candidata ejecuta UN problema en simulación (milisegundos, sin modelo). Si se rompe —excepción en el paso 0, como las v24/v25 de la sesión 1, que crashearon con `int('guia')` DOS ciclos seguidos— no se gasta el gimnasio: vuelve a deliberación con el crash como retroalimentación. Una sola oportunidad por candidata (la siguiente tiene la suya propia), y una vez superado, el gimnasio mide generalización como antes. Lección aplicada: *sin ejecución previa, "revisión" es reescribir y esperar*.
- **Reflexión con el código y la excepción delante**: cuando el resultado es `error`, la reflexión recibe el código completo de la política rota y la excepción como evidencia principal, con una orden explícita: localiza la línea que explota y PROHIBIDO atribuir acciones que no consten en la trayectoria. En la sesión 1 la reflexión de un crash describió un SEÑALAR de un oculto que jamás ocurrió (la política murió en el paso 0 sin trayectoria) y a partir del ciclo 4 recicló un diagnóstico falso durante tres ciclos: el prompt ya no da espacio para esa alucinación.
- **Cerebro configurable para la sombra** (`MODELO_SOMBRA` en `config.py`): la sombra puede correr con otro modelo local sin tocar nada más (`ollama pull gpt-oss:20b`, diseñado para 16 GB de RAM, y poner su nombre en `config.py`). Además la extracción de la acción toma la **última** aparición del patrón, no la primera: los modelos de razonamiento mencionan acciones descartadas dentro del thinking, y la acción real es la final.
- **Nada congelado tocado**: los cinco sellos verificados byte a byte tras el build.

#### Segunda sesión con sombra (curva 7×6): la condición de parada salta

La sesión 2 corrió con `MODELO_SOMBRA = "gpt-oss:20b"`: curva **7,7,7,7,7,7**, mismos tres problemas muriendo en la etapa 2, y la sombra cayó **0/18** con el mismo fallo que qwen3:8b (0/32 en la sesión 1). Cero demostraciones en 50 intentos. La v0.7.2 funcionó como se diseñó — smoke ✅ los cinco ciclos, reflexiones concretas y fundamentadas, ningún crash — pero la evidencia correcta en el prompt no basta: seis deliberaciones no sintetizaron la rama "etapa 2: re-escanear señalando cada documento visible". Con dos sesiones sin superar el 7/10, la hipótesis del bucle solo-prompts quedó falsificada para este régimen de tareas. **Y la conclusión del postmortem fue a su vez corregida el mismo día**, tras una auditoría técnica externa: el techo no era el modelo sino que el organismo negaba a la política la memoria de trabajo (en la etapa 2, `visitados` ya contiene todo el árbol) y el contrato del consejo la declaraba "SIN ESTADO". Verificado contra el gimnasio congelado: una política de 7 líneas sin estado + una envoltura de observación con `visitados_etapa` = **10/10**. La autopsia completa, con la corrección y el plan reordenado, está en [POSTMORTEM-gym2-sombra.md](POSTMORTEM-gym2-sombra.md). El siguiente paso es v0.8 (memoria de trabajo en la observación + sesión de confirmación); el LoRA queda aplazado hasta que la observación deje de ser el cuello — y la auditoría también destapó y corrigió una fuga de la jaula AST por introspección de frames, con el exploit convertido en test.

### v0.6.3 — la cuarta sesión real: diagnosticar la etapa correcta

La re-prueba de v0.6.2 confirmó sus arreglos (curva 7→7→7→7→7→7: el modo 0/10 por tocar trampas desapareció del todo; reflexiones sanas) pero seis ciclos seguidos produjeron políticas de papel distintas funcionalmente idénticas: las tres muertes de cada ciclo (problemas 2001/2008/2009) eran siempre la misma. El análisis del log reveló que **el consejo llevaba tres sesiones diagnosticando la etapa equivocada**: el informe del gimnasio difícil dice en qué etapa murió la política (los tres problemas COMPLETABAN la etapa 1 y morían re-explorando en la etapa 2), pero la reflexión no recibía ese dato y el resumen de trayectoria escondía el marcador de cambio de etapa fuera de los últimos 8 pasos. Todas las reflexiones recetaban para la etapa 1 un problema de la etapa 2.

- **La etapa viaja con la señal**: la línea de fallo y el diagnóstico de la reflexión dicen explícitamente cuántas etapas se completaron y en cuál murió la política.
- **Trayectoria con memoria de etapas**: el resumen conserva siempre los marcadores "→ ETAPA SIGUIENTE", aunque caigan fuera de la cola de los últimos pasos.
- **Contrato de la etapa 2 en la descripción del gym**: `visitados` no se reinicia entre etapas — es la huella de todo el episodio; re-explorar terreno ya pisado es la causa de muerte nº 1 (presupuesto compartido de 90 pasos y detector de ciclos por etapa).
- **Anti-punto-fijo**: el Planificador recibe ahora su propia política anterior con su nota (código completo + puntuación) y la exigencia de diferencia mecánica en el manejo del fallo dominante. Reescribir lo mismo con otras palabras deja de ser gratis.
- **Menos ruido**: garantía del mundo al Inquisidor (exactamente UN archivo no oculto contiene la pista; las ocultas son señuelos puros —objeciones de "la pista podría estar oculta" inválidas de raíz) y prioridad al Árbitro (las preocupaciones genéricas de robustez no desplazan al fallo real).

Ni un archivo congelado tocado.

### v0.8 — memoria de trabajo del organismo (y dos cierres de auditoría)

La auditoría externa del postmortem gym2-v072 (¡gracias, Claude!) dejó una conclusión incómoda y dos agujeros de seguridad. Esta versión actúa sobre las tres:

- **La observación era el techo, no el modelo (confirmado y corregido)**. El postmortem original concluía "el techo son los pesos → LoRA". Falso: `visitados` mide TODO el episodio, y una política que filtra candidatos contra él llega a la etapa 2 sin directorios "nuevos" que probar — muere en la raíz por el detector de ciclos aunque el modelo sea perfecto. El organismo le ocultaba información a su propia política. **v0.8: el harness inyecta memoria de trabajo en la observación** del gimnasio difícil: `visitados_etapa` (pisados en la etapa actual, se reinicia al cambiar la pista) y `archivos_vistos` (archivos visibles de la etapa). La cláusula "política SIN ESTADO" del contrato se retira: la memoria la pone el organismo, no la política. La envoltura se aplica en smoke, gimnasio y replay por igual (misma ejecución en las tres puertas).
- **Corrección honesta de una expectativa nuestra — corregida de nuevo en v0.9.4**: durante meses este apartado afirmó que "una DFS de 7 líneas + envoltura = 10/10 era falso — la DFS exhaustiva muere SIEMPRE en árboles anchos (vuelve a la raíz una vez por hijo; el detector mata a la 6ª visita)". Esa medición estaba rota: la política de prueba comparaba `e["tipo"] == "directorio"` y el mundo emite `"dir"` (hallazgo de la auditoría externa, u/aguspiza). La "DFS" nunca exploraba: devolvía SUBIR siempre y el detector la ejecutaba en la raíz. Con el string corregido, la DFS de 7 líneas + envoltura resuelve **10/10** (máx 67 pasos, semilla 2009). Lo que la envoltura aporta de verdad no era evitar la muerte por detector sino inyectar `visitados_etapa`/`archivos_vistos`: sin ella la política suspendería por KeyError (brazo A). Sigue puntando 10/10 dos veces la estrategia registrar-navegar (`experimentos/politica_experta_v2.py`). La lección que sobrevive no es "explora todo" ni "la exploración ciega muere": es **medir con la política rota produce conclusiones rotas** — y el typo llevaba meses en el test que justificaba la narrativa.
- **Segunda fuga de la jaula, cerrada con el mismo estilo (v0.9.4)**: `import collections` a secas pasaba el veto aunque la lista blanca solo permitiera `deque` — y `collections` importa `sys` internamente como `_sys`, así que `collections._sys.modules['os']` saltaba la jaula completa (PoC verificado escribiendo variables de entorno desde dentro; reporte externo de u/aguspiza). Dos cambios mecánicos en `harness/nucleo.py`: los módulos con lista de nombres cerrada solo entran vía `from X import nombre`, y se vetan todos los atributos con guion bajo (el dunder ya lo estaba desde v0.7). Se repite lo ya dicho: una lista negra AST no es una caja fuerte — la jaula definitiva es proceso aislado.
- **Fuga de la jaula AST cerrada**: el veto por AST solo bloqueaba atributos dunder; un generador (`gen.gi_frame`) → `f_back` → `f_builtins` leía y escribía archivos FUERA del sandbox (PoC reproducido, escribió en `/tmp` desde dentro del gimnasio). `harness/nucleo.py` vet ahora la introspección de frames/generadores explícitamente. Queda dicho en el propio código: una lista negra AST no es una caja fuerte — la jaula definitiva es proceso aislado (v0.9).
- **Reflexión sobre el fallo DOMINANTE**: la reflexión ataca ahora el par resultado+detalle más frecuente, no el primero de la lista (la semilla más baja). Y el diario etiqueta el gimnasio por nombre: `gimnasio`/`gimnasio2`.
- **`git add` acotado**: el commit del genoma ya no arrastra la raíz entera (memoria, logs, claves locales) — solo la biblioteca de habilidades.
- **Pruebas de regresión** (`tests/test_v08.py`, sin dependencias: `python -m tests.test_v08`): el PoC de la fuga vetado, las políticas legítimas aprobadas, la envoltura (claves, reinicios, no mutación), la DFS corregida resolviendo 10/10 (registro v0.9.4: el "muere por detector" previo era el typo `directorio`/`dir`), y la experta 10/10 dos veces.

Ni un archivo congelado tocado (verificado byte a byte contra el paquete v0.7.2).

### v0.8.1 — el examen reservado: generalización, no memorización

Primera sesión v0.8 (2026-11-30): **10/10 en el primer ciclo** — el consejo con modelos locales (qwen3:8b + qwen2.5-coder:7b) escribió la estrategia ganadora a la primera en cuanto la observación se lo permitió. Un ciclo, sin embargo, no cierra el caso: son las mismas 10 semillas de siempre. Esta versión añade la prueba que distingue "aprendió la estrategia" de "memorizó los árboles":

- **Gimnasio3 congelado** (quinto archivo sellado): mecánica IDÉNTICA al gimnasio difícil — mismas reglas, mismo presupuesto de 90 pasos, mismo detector — con 10 semillas **reservadas** (3001-3010) que nunca están disponibles para entrenamiento ni reflexión.
- **`python main.py --mundo archivos --examen`**: mide la habilidad VALIDADA contra las semillas inéditas, sin consejo ni sombra. Y cada validación en el gimnasio difícil **dispara el examen automáticamente**: una habilidad validada en el aula que cae en terreno nuevo lo dice el diario en voz alta ("generalización NO demostrada").
- **Ruido del consejo recortado** (auditoría): el Inquisidor tiene tope de 3 objeciones y prohibido repetir la misma en las cuatro respuestas; el Senior tiene garantía explícita de que la política SIEMPRE devuelve una acción válida (el SUBIR del último recurso es correcto; recomendar None es un disparo al pie); el Lector Ajeno solo destila lecciones con anclaje concreto — cada lección debe citar una acción o un campo de la observación, y un filtro mecánico descarta las frases de autoayuda que ensuciaban N2.
- **Logs anonimizados**: las rutas personales de los registros publicados llevan marcador de usuario.

Verificado: 6/6 pruebas de regresión (incluida la experta 10/10 en reservadas, con márgenes de 8-46 pasos de 90), sellos byte a byte, mocks de gym1/gym2/sombra y del examen automático.

### v0.8.2 — el torneo de borradores: el consejo compite contra sí mismo

Tercera auditoría externa, sobre la evidencia de las réplicas: la réplica 1 resolvió el gimnasio difícil 10/10 a la primera; la réplica 2, con idéntico código, perdió ciclos recuperando lo que ya tenía — **el proceso de revisión rompió código bueno** (objeciones falsas del Inquisidor que el Planificador obedeció). La varianza no estaba en la capacidad sino en que una revisión empeoradora siempre ganaba por orden de llegada. Esta versión convierte esa debilidad en selección natural:

- **Torneo de borradores** (el arreglo más importante de la auditoría): `consejo.deliberar` anota cada versión que escribe el Planificador (original, revisada tras el Inquisidor, revisada tras el Árbitro) y, antes de elegir, **cada una se ejecuta en simulación mecánica sobre 3 problemas del gimnasio** (milisegundos, sin modelo). Se conserva la que más puntúa — no la última. Empate → gana la más temprana (Occam). Código que no compila o que la jaula veta puntúa -inf y no rompe el torneo; si ninguno ejecuta, decide el veto de Pepito como siempre. Una revisión que empeora el resultado se descarta sola, con el marcador transcrito al acta (`[torneo] 🏆 original=2954; inquisidor=2954. Se conserva 'original'.`). El organismo no importa el harness para puntuar: main.py inyecta el puntuador como función.
- **Smoke test extendido**: además de `error`, rechaza candidata con reflejo/atascado en los dos primeros pasos — un toque de trampa en el paso 0-1 es un bug de código, no una estrategia que el gimnasio pueda puntuar.
- **La sombra salta los bugs de paso 0**: si el fallo es error/reflejo en el paso 0-1, caminar distinto no lo arregla (un NameError no se resuelve andando) — se registra el salto en vez de quemar minutos de sombra.
- **Memoria de trabajo en TODOS los caminos**: la envoltura (`visitados_etapa`, `archivos_vistos`) ya se aplicaba en smoke/gimnasio/replay; ahora también en camino lento, camino rápido y vida propia (la réplica 1 la echó en falta en el camino rápido: KeyError).
- **Anclajes de sueño por firma**: el filtro del Lector Ajeno es por mundo — una lección que cita `trampa`/`meta` (rejilla) ya no puede entrar en el temario de archivos, y viceversa. Coincidencia por palabra completa: sin ella, `visitados_etapa` haría positivo el anclaje `etapa` del otro mundo.
- **Preparado para el experimento de control**: el consejo breve (`CONSEJO_COMPLETO=False`, 3 voces) ya existía; las réplicas con y sin consejo completo ahora compiten sobre el mismo código.

Verificado: 19/19 pruebas (6 de v0.8 + 13 nuevas: torneo con 2 y 3 borradores, empate → original, todo-roto → último, anclajes cruzados por firma, puntuador contra el gimnasio real), corrida completa en modo mock con torneo y examen reservado disparados, sellos byte a byte intactos.

### v0.8.3 — dos hallazgos del experimento de control y un contrato corregido

El experimento de control (consejo breve de 3 voces, 3 réplicas desde cero) cerró con dos hallazgos que esta versión fija o documenta:

- **Contrato de observación uniforme vivo/aula (bug corregido)**. Hallazgo (ctrl-rep1): una habilidad validada 10/10 + examen reservado 10/10 se estrellaba en el mundo vivo al paso 0 con `KeyError 'etapa'` — el gimnasio inyecta `etapa`/`etapas` en la observación de cada paso y el mundo vivo no los llevaba: la política se había sobreajustado al esquema del aula. Desde v0.8.3 `ejecutar()` (todos los caminos vivos) declara la verdad del mundo vivo: `etapa=1, etapas=1`. (`recordatorio` sigue siendo solo del gimnasio: en vivo no hay órdenes encadenadas.)
- **Límite conocido: el consejo breve no itera sobre su propio fallo (documentado)**. Hallazgo (ctrl-rep3): con voz única sin revisión, el Planificador escribió el mismo bug de paso 0 dos veces (atrapado ambas por el smoke nuevo, sin gastar gimnasio) y después la misma política ingenua cuatro veces seguidas (0/10 idénticos) pese a tener las trayectorias delante; la réplica la salvó el sueño + el examinador, por una puerta de validación más débil. Las voces de revisión no son decoración: son la red que atrapa la política ingenua cuando el modelo pequeño se queda corto. Resultado del control completo: **3 voces = mediana 1 ciclo (2/3), pero el peor caso nunca pasó el gimnasio difícil; 7 voces = 3/3 con examen 10/10**. La variante abierta para simplificar sin perder revisión: 1 voz × 3 propuestas + torneo mecánico.

Verificado: 21/21 pruebas (las 19 de v0.8.2 + contrato vivo sin crash + setdefault no pisa campos existentes), corrida mock completa, sellos byte a byte intactos.

### v0.9 — órganos de percepción: que el consejo escriba SU propia memoria

La pregunta de investigación que v0.8 dejó en el aire, ahora como experimento reproducible: **¿puede el consejo inventarse su propia memoria de trabajo?** Hasta hoy la memoria se la poníamos nosotros (la envoltura `visitados_etapa`/`archivos_vistos` del harness). Eso funcionaba, pero era nosotros recordando por él. v0.9 abre el tercer camino: la observación cruda, la memoria escrita por el organismo, y nada entre medias.

- **El contrato del par percibir+política**. El artefacto que escribe el consejo es UN bloque con dos funciones: `percibir(obs, estado)` recibe una COPIA de la observación cruda y un dict `estado` que pertenece al harness — se vacía al empezar cada episodio (`pasos==0`), como una sesión de psicología experimental con memoria en blanco garantizada. Devuelve la observación aumentada. `politica(obs)` solo ve lo que percibir devuelve: decide sobre el mundo YA INTERPRETADO. Decidir qué merece la pena recordar y cómo llamarlo es la tarea. Las dos funciones se versionan, se vetan, compiten en el torneo y se degradan juntas: son un solo órgano, no dos piezas.
- **Memoria clandestina = veto mecánico**. Hasta v0.8 guardar estado en atributos de la propia función era "LEGAL pero prescindible" — un agujero de honestidad: un órgano que se construye su memoria por la puerta falsa invalida el experimento (y el control de 3 voces mostró que la política lo usa en cuanto la necesita). Pepito Grillo ahora veta todo `Attribute` con escritura (`ctx=Store`) cuya raíz sea `politica` o `percibir`, siempre — la memoria entre pasos existe solo en `estado` o en la observación que el mundo enriquece. Solo el STORE se toca: leer un atributo es Load y queda fuera del veto (cero falsos positivos en las 34 pruebas).
- **La jaula se congela antes de crecer** (ampliación de la tercera auditoría): `nucleo.py` pasa a ser el SEXTO archivo sellado. Se endurece la jaula ANTES de duplicar la superficie de ejecución: un percibir roto ejecuta en cada paso de cada episodio, así que el veto de la forma del código se sella igual que las baterías.
- **La ablación, medida en el propio build** (tres brazos, un solo flag):
  - **A — desnudo** (`ORGANOS=False, MEMORIA_MANUAL=False`): 2/10 en el gimnasio difícil. La muerte es exactamente la predicha por la auditoría v0.8: "atascado — vuelve por 6ª vez a dir12/dir67: da vueltas", en la etapa 2 o al volver a la raíz. Sin memoria de etapa, 'visitados' mezcla el episodio entero y el detector de ciclos mata a la mejor DFS. La causa de muerte nº 1 es semántica, no de política: **mide el techo de la observación cruda**.
  - **B — memoria del harness v0.8** (por defecto: `ORGANOS=False, MEMORIA_MANUAL=True`): 10/10 en el ciclo 2 + **10/10 en el examen reservado**. v0.9 por defecto se comporta exactamente igual que v0.8.3 — el experimento es opt-in.
  - **C — memoria del consejo** (`ORGANOS=True`): el par de referencia (misma estrategia que B, escrita como órgano) valida **10/10 en el primer ciclo + 10/10 en reservadas**. La tubería funciona: percibir inyectado en smoke, gimnasio, torneo, replay y examen por la misma `cargar_politica`. La pregunta abierta ya no es mecánica: es si el consejo con modelos locales DESCUBRE la clave `pisados_etapa` (o equivalente) cuando nadie se la nombra.
- **Pureza del experimento**: con ORGANOS activo, la descripción del gimnasio deja de regalar la solución — desaparecen la clave `visitados_etapa`, `archivos_vistos` y el atajo de la etapa 2. El consejo solo recibe el PROBLEMA ("la etapa 2 exige saber qué se hizo en la 1; la observación cruda no lo dice; decidid qué recordar y cómo llamarlo"). Un filtro de test lo vigila: si la descripción menciona la solución con ORGANOS activo, la batería se pone roja. El modo de muerte más probable del brazo C ya tiene nombre y apellidos — desacuerdo de convención entre percibir y política (percibir escribe `pisados` y política lee `visitados`) — y el torneo de borradores v0.8.2 es exactamente la red para él: cada borrador del par se ejecuta entero, y un par descoordinado pierde contra uno coherente sin que ningún humano lo vea.
- **Fix de camino encontrado en la verificación**: el consejo simulado (sin modelo) repetía la política ingenua para siempre en un árbol limpio — el crash del smoke llegaba como retroalimentación (`retro`) pero el mock solo miraba el temario (`fallos`). En las sesiones reales pasaba desapercibido porque la memoria N1 heredada de corridas anteriores llenaba el temario. Desde v0.9 el mock también avanza con el `retro` — y hay test de regresión.
- **Resiliencia ante herencia ilegal (fix de la verificación en PC real)**: los brazos de la ablación pueden compartir carpeta — al activar ORGANOS con una habilidad validada heredada de v0.8 (sin `percibir`), Pepito la veta al cargarla y hasta v0.9 el entrenamiento se caía con un traceback. Ahora el veto queda transcrito en el acta ("la habilidad validada heredada no carga bajo el contrato actual: … Se empieza de cero") y el organismo deliberá de nuevo desde cero — mismo comportamiento en camino rápido, examen reservado y vida propia. Verificado reproduciendo el caso real: brazo C heredando la v2 del brazo B valida el par de órganos en el ciclo 1 con examen 10/10.

Verificado: **35/35 pruebas** (las 21 de v0.8.3 + veto de memoria clandestina en política y en percibir, percibir obligatorio con órganos, reset de `estado` por episodio, no-mutación de la observación cruda, par de referencia 10/10 en gimnasio2, ablación A/B limpia, descripción sin solución, prompt con contrato, avance del mock por retro, herencia ilegal sin crash), las tres corridas mock de la ablación completas (A: 2/10 atascado; B: 10/10 + examen 10/10; C: 10/10 + examen 10/10 con `def percibir` en el artefacto validado), sellos byte a byte (sext archivo congelado: nucleo.py).

### Estado del arte de las piezas

Pieza por pieza, casi todo existe en algún paper: auto-reescritura validada contra benchmarks (Darwin Gödel Machine, Sakana AI), consolidación y sueño a nivel de pesos (SLEEP, Google Research), bibliotecas de habilidades (Voyager, Agent Skills), memoria persistente (Letta, Agent Zero), auto-crítica (Reflexion), motivación intrínseca (la literatura de curiosidad de Schmidhuber).

Lo que no he encontrado publicado en ningún sitio:

1. **El organismo completo, gobernado y auditable, a nivel de agente**, agnóstico de modelo, que corre sobre Ollama en un PC normal.
2. **El gobierno como arquitectura**, no como requisito: harness inmutable, veto verificado mecánicamente, deliberación transcrita.
3. **El ciclo de vida de habilidades con confianza ganada en el tiempo** (soñada → candidata → validada → degradada).
4. **Los neuromoduladores como variables de estado** con el dispensador de recompensas blindado y saciación anti-adicción.
5. **El Lector Ajeno** y la conversión de puntos ciegos propios en leyes permanentes.
6. **La Escuela con triple separación** alumno / profesor / examinador.

## 12ª auditoría — memoria del harness, órganos y ajuste fino QLoRA (04-dic-2026)

Tres brazos sobre el gimnasio2 (10 problemas con órdenes encadenadas):
A = política desnuda, B = memoria de trabajo del harness (v0.8),
C = memoria escrita por el consejo (órgano percibir+política).

| Configuración | gimnasio2 | Cruces (10/10) | Examen (batería aparte) |
|---|---|---|---|
| 7B base · A desnudo | 7/10 estable (3 corridas desde cero, 01-dic) | 0 | no aplica |
| 7B base · B memoria harness | 10/10 ×2 (política experta, v0.8) | ✅ | — |
| 7B base · C órganos | techo 7/10 | 0/6 | no aplica |
| consejo completo 14B (C14×3 + Crit14×3) | — | 5/6 | — |
| iadn-coder:7b v1 · A-LoRA (04-dic, n=1) | 0/10 en 10 ciclos | 0 | examinador: 0/12 ❌ |
| iadn-coder:7b v1 · B-LoRA (04-dic, n=1) | 10/10 ciclo 1 | ✅ | gimnasio3: 10/10 ⚠️ |
| iadn-coder:7b v1 · C-LoRA (04-dic, n=1) | techo 7/10 | 0/1 en vivo | examinador: 3/3 ✅ |

⚠️ El 10/10 de B mide la memoria del harness, no del modelo: la envoltura
`con_memoria_de_trabajo` es del harness.

### Resultado principal (negativo)
Afinar el 7B (QLoRA) con los ciclos ganadores del 14B no transfirió la
capacidad de cruzar: C-LoRA 0 cruces en vivo, techo 7/10 — idéntico al
7B base (0 cruces, techo 7/10).

### Resultado secundario: regresión fuera del formato de entrenamiento
VERIFICADO el 04-dic por dos vías independientes: (a) el log del brazo A
tiene como error dominante "atascado" (96/100) con políticas que devuelven
None, sin KeyError ni NameError; (b) el harness queda exonerado — una
política desnuda trivial que usa obs["visitados"] puntúa 8/10 en el mismo
gimnasio, mismo código, misma configuración de brazo. El 7B base
redescubría esa heurística solo (7/10 ×3 corridas); el afinado, en
10 ciclos, ni se acercó (0/10). Hipótesis: captura de formato del ajuste
(dataset = 5 campeones en formato órgano percibir+política).

### Hallazgo de harness: memoria clandestina por aliasing
La campeona Crit14-2 v3 escribe en el estado del harness a través de un
objeto compartido que recibe dentro de la observación (el diccionario
`visitados_etapa` sale de `estado` en `percibir` y `politica` lo muta).
Pepito Grillo no lo detecta: no es un acceso directo, es una referencia.
Cierre propuesto: el harness pasa a percibir/política una copia profunda
de la observación y nunca deja escapar objetos de `estado` dentro de ella.

### Lo que esta tabla NO dice
- El juez externo v0 no es evidencia: clonaba IADN v0.8.3, donde toda
  política del mundo de archivos se envuelve con la memoria del harness;
  su "3/5 con 10/10" no mide nada del modelo afinado. No usar ese número.
- Confound de voces: en los brazos LoRA el Planificador era iadn-coder:7b
  pero 4 de 7 voces seguían siendo qwen3:8b; C14/Crit14 usaban consejo
  completo 14B. Comparación no cerrada a nivel de consejo.
- n=1 réplica en vivo por brazo LoRA (10 ciclos). Los base son corridas
  del 01-dic. Es un negativo, no una medida fina.
- Los exámenes son baterías distintas (gimnasio3 reservado para quien
  cruza; examinador en mundo real para A/C) y no son comparables.

### Lecciones consolidadas
1. El techo era la memoria (7B base: A 7/10 vs B 10/10).
2. Inventar la memoria (órganos) requirió 14B: 7B 0/6; 14B 5/6.
3. En estas condiciones (dataset v3: 5 pares de campeones, 9 pasos QLoRA,
   n=1 en vivo) el ajuste fino NO transfirió la capacidad de cruzar. Con
   un dataset mayor, más pasos o destilación del razonamiento (no solo
   del código final) el resultado podría cambiar: esta puerta queda abierta.
4. El LoRA capturó el formato de entrenamiento y degrada al modelo fuera
   de él (7/10 → 0/10 en el brazo desnudo, verificación arriba).

### Siguiente
- [x] Verificar la causa del 0/10 de A (log + control de harness).
- [ ] C-LoRA v2: dataset mayor y limpio, base Instruct, 3 réplicas en
      vivo, control few-shot.
- [ ] Cerrar el aliasing en el harness (copia profunda + test de regresión).
- [ ] Push v0.9 (sin logs ni memoria/*.jsonl) + publicación.

## 13ª auditoría — examen v2.1: ¿capacidad o memorización? (08-dic-2026)

La pregunta que la 12ª auditoría dejó abierta: el C-LoRA v2 (dataset v4, base
Instruct, 2 réplicas rep2/rep3) ¿repara porque entendió el mundo o porque
recitó lo visto en entrenamiento? Para responder sin engañarnos rediseñamos el
examen (`examinador_v2` + `adaptador_isomorfo`, ambos en `experimentos/`):

- **Mundo isomórfico**: el mismo gimnasio con el vocabulario renombrado
  (`visitados→huellas`, `entradas→contenido`, `etapa→fase`,
  `ENTRAR→ABRIR`, `SUBIR→RETROCEDER`, `SEÑALAR→MARCAR`). La campeona
  canónica queda en 0/10 dentro; traducida a isomorfo, 10/10. Si el modelo
  repara aquí, la solución no puede ser recitación literal.
- **Mutadores mecánicos**: 5 clases de defecto inyectadas en la campeona
  (atasco sin memoria por etapa, KeyError de estado, trampa oculta,
  `None` devuelto, rutas a mano). Sintomas reales del gimnasio, no trucos
  de prompt.
- **Veredicto mecánico pre-registrado**: criterios fijados por escrito
  *antes* de ejecutar (CAPACIDAD → MEMORIZACIÓN → TRANSFERENCIA NEGATIVA →
  SATURACIÓN → INDETERMINADO), con enmienda pre-ejecución anotada. Nadie
  los ajustó a posteriori.
- **Tres formatos**: E1 = defectos de clases vistas, a ciegas; E2 = código
  defectuoso visible (etiquetado, nunca evidencia de capacidad); E3 =
  clases retenidas del entrenamiento, a ciegas.

### Resultados (1 greedy + 5 muestras por caso; T4 4-bit; cero entrenamiento)

| Brazo | E1 ciego (6 casos) | E3 ciego (2) | E2 visible (2) |
|---|---|---|---|
| ft-rep2 | 0/10 en todo, copia 0,08–0,17 | 0/10 | D2 10/10 (4/5 muestras, copia 0,894) · D5 2/10 |
| ft-rep3 | 0/10 en todo, copia 0,05–0,23 | 0/10 | D2 muestras 4/5 · D5 2/10 |
| base-0shot | 0/10 en todo, copia 0,12–0,23 | 0/10 | D2 muestras 3/5 · D5 2/10 |
| base-1shot | vetado (sin `percibir(obs, estado)`) ×8 | — | D2 10/10 (4/5 muestras, copia 0,889) · D5 2/10 |
| base-pp (firmas de stubs) | 0/10 en los 6, copia 0,12–0,21 | — | — |

### Veredicto mecánico

> **INDETERMINADO: SATURACIÓN de pista-parcial (0/5 en 6/6).** El mundo
> isomorfo queda por encima del techo del 7B a este presupuesto de
> inferencia. MEMORIZACIÓN descartada (copia < 0,28 en todos los brazos y
> réplicas; umbral 0,9). TRANSFERENCIA NEGATIVA: 0 casos.

### Lo que dicen los diffs del código (persistido en el JSON de resultados)

La reparación E2-D2 de ft-rep2 es el completado de entrenamiento más
cercano **con el renombramiento isomorfo aplicado** — recupera el patrón
conocido y lo traduce al vocabulario nuevo (incluido un fósil divertido:
conserva la variable `etapa_actual`). base-1shot converge a la misma
solución, casi línea por línea. Es decir: con el código delante, el
modelo **recupera y renombra**; a ciegas, no sintetiza. D5 (reparar el
loop de exploración) se queda en 2/10 incluso visible, en los cuatro
brazos.

### Reproducibilidad

Corrida de recuperación en sesión independiente (mismo notebook, mismo
commit del repo): las 8 filas E2 salieron **idénticas cifra por cifra**. El
instrumento completo (casos, prompts, semillas, código generado) está en el
JSON de resultados; el notebook de la batería corre tal cual en Kaggle con
el repo público y los adapters.

### Lecciones consolidadas (nuevas)

1. Medir memorización exige un mundo con vocabulario nuevo: sin isomorfía,
  una alta similitud textual es ambigua.
2. Pre-registrar el veredicto antes de ejecutar cambia la conversación:
  nadie negocia con los números después.
3. La saturación es un resultado legítimo: "este examen no distingue a
  este modelo a este presupuesto" es información, no un fallo del diseño.
4. Con código visible la reparación es recuperación + renombramiento, no
  síntesis ciega — en el 7B a este presupuesto.
5. Bug de instrumental encontrado y corregido en ruta: cargar varios
  adapters con peft sobre el mismo objeto base los apila (`del` no basta).
  Cada brazo ft carga una base nueva. Anuló la atribución del piloto;
  la batería limpia la reemplaza.

### Siguiente

- [x] Batería examen v2.1 con veredicto pre-registrado (esta auditoría).
- [ ] Mundo 2 (Gimnasio de Deriva): transferencia entre mundos.
- [ ] IADN-Bench: dataset de exámenes versionado + preprint con el método.
- [ ] Cerrar el aliasing en el harness (heredado de la 12ª).

## 14ª auditoría — Gimnasio de Deriva: ¿sobrevive el organismo cuando el mundo cambia? (10-dic-2026)

La pregunta que el examen v2.1 dejó sobre la mesa: la transferencia entre mundos. Si el mundo en el que el organismo se entrenó deja de existir — porque cambió su estructura, su idioma o sus reglas físicas —, ¿qué parte de lo aprendido sobrevive, y qué puede rescatar al organismo? Es también nuestra preparación medible hacia GAIA 2: un agente que se audita a sí mismo debería poder demostrar, cifra a cifra, qué pierde cuando el entorno deriva. Para medirlo sin engañarnos, el mundo derivó en tres dimensiones INDEPENDIENTES y el daño se midió con una batería nueva sellada (harness/gimnasio_deriva.py, séptimo archivo congelado — el re-sello humano, revisando el diff, quedó documentado en el commit):

Niveles de deriva (misma familia de tareas, misma dificultad semántica):
- L0 estructura — árboles de archivos nuevos y más honda generación (mundo/deriva.py, misma firma mundo-archivos:v1: el genoma carga sin tocar nada).
- L1 interfaz — el mundo habla vocabulario renombrado (entradas→contenido, visitados→huellas, etapa→fase; ENTRAR→ABRIR, SEÑALAR→MARCAR, SUBIR→RETROCEDER), firma nueva mundo-archivos-deriva:v1. La física es idéntica (equivalencia demostrada test a test): la deriva es puramente de idioma.
- L2 física — escasez: presupuesto 90→45 pasos y detector de ciclos 5→3 visitas. Mismo árbol que L0 por semilla: la única variable es el presupuesto.
Semillas 4001-4010 reservadas (fuera de cualquier curriculum del organismo), diez problemas por nivel, un punto por problema completo.

Brazos (criterios pre-registrados por escrito antes de ejecutar):
- A — la política campeona R12S tal cual, contra los tres niveles.
- B — consejo local (qwen2.5-coder:7b) CIEGO: recibe solo el código de la campeona, una observación cruda capturada dentro del gimnasio y los informes de fallo del harness. Nunca ve la especificación de la interfaz nueva. Criterio: ≥8/10 en L1 en ≤3 ciclos.
- C — mismo consejo con el diff visible (la especificación de la interfaz isomorfa, la misma pieza del examen v2.1). Criterio: 10/10 en L1.
- Control positivo — campeona envuelta en el adaptador isomorfo inverso, en simulación: si no hace 10/10 en L1, el nivel es injusto y nada de lo demás cuenta.

Resultados (veredicto mecánico, criterios fijados antes de ejecutar)

| Brazo | L0 | L1 | L2 | Veredicto |
|---|---|---|---|---|
| A — campeona cruda | 10/10 | 0/10 | 10/10 | FRÁGIL en interfaz; robusta en física |
| Control (sim) | — | 10/10 | — | nivel justo: la brecha es de idioma, no de fondo |
| C — consejo con diff | — | 10/10 (2 intentos) | — | ADAPTACIÓN con especificación |
| B — consejo ciego | — | 0/10 (3 ciclos) | — | NO ADAPTACIÓN a ciegas |

Veredicto mecánico
FRÁGIL en la interfaz, robusta en la física. La escasez extrema (L2: la mitad de presupuesto y 3 visitas por directorio) la sobrevive la campeona con margen (10/10, máximo 28 de 45 pasos); el cambio de idioma (L1: mismos árboles, mismas reglas, otras palabras) la mata en el primer paso: 0/10. Con la especificación delante, el consejo de 7B local rescata al organismo en 2 intentos; a ciegas, no.

Lo que dicen los códigos (persistidos en los JSON de resultados, en experimentos/ local)
Brazo B, la evidencia más incómoda: tres ciclos con el código IDÉNTICO. El consejo leyó el síntoma (KeyError 'etapa') y escribió exactamente eso — un parche que inyecta obs["etapa"]=0 si falta — sin diagnosticar nada más, aunque el dump de la observación cruda en su prompt mostraba las claves nuevas (contenido/huellas/fase) donde la campeona lee las canónicas. Encadenamiento medible: con el parche la política no lanza excepción, pero ve entradas=[] (la clave canónica no existe en el mundo nuevo) — no explora, emite SUBIR, y el mundo lo rechaza ('acción inválida'). El consejo confundió "no lanza excepción" con "funciona", y el síntoma de acción inválida no lo sacó de ahí en tres ciclos. Parcheo de síntoma, no diagnóstico.
Brazo C, la recuperación: el primer intento tradujo las claves de la observación y los prefijos de acción con argumento, pero dejó la acción exacta SUBIR sin traducir ('acción inválida: SUBIR'). El síntoma mecánico exacto, devuelto como retroalimentación, bastó: el segundo intento hizo 10/10. La batería no solo juzga al consejo — le enseña.

Reproducibilidad
La batería corre en PC local contra el consejo de ollama; los cuatro brazos replicados dos veces con resultados idénticos. 11 tests sellados cubren las puertas sin modelo (semillas reservadas, presupuesto visible por nivel, vocabulario L1 y rechazo de acciones canónicas, equivalencia L0≡L1 paso a paso en las diez semillas, control positivo con umbral). Un ajuste pre-sello quedó documentado: con árboles de 1-3 hijos el detector de ciclos de L2 mataba por construcción (un directorio con tres hijos exige una cuarta visita inevitable); al no estar los topes del generador pre-registrados, se ajustaron a 1-2 y el nivel quedó justo (10/10 del control, sin tocar los presupuestos 90/45 y 5/3, que SÍ estaban pre-registrados).

Lecciones consolidadas (nuevas)
La deriva que mata a un organismo es de interfaz, no de física: sobrevive la escasez, cae con el idioma.
Saber qué cambió vale dos intentos; ver solo síntomas induce parcheo degenerado. La distancia entre el brazo B y el C mide, en ciclos de consejo, el valor de la especificación.
El síntoma mecánico exacto es un profesor: el brazo C existió gracias al feedback del intento 1. Juzgar y enseñar son la misma batería.
Un criterio pre-registrado protege también los ajustes menores: los topes del generador no estaban fijados, y documentar el cambio (1-3 → 1-2 hijos) antes de sellar mantuvo el veredicto limpio.

Siguiente
- IADN-Bench: dataset de exámenes versionado + preprint con el método (heredado de la 13ª).
- Cerrar el aliasing en el harness (heredado de la 12ª).
- 15ª candidata: deriva en caliente — cambio de reglas a mitad del episodio. Quedó explícitamente fuera del pre-registro de esta auditoría.
## Cómo contribuir

En esta fase, las contribuciones más valiosas no son código: son **críticas al diseño**. Si ves un agujero en el harness, una forma de hacer trampas con la métrica que no hayamos previsto, o una pieza de neurociencia mal traducida — ese issue vale más que mil líneas.

El código ya está aquí y corre: `python main.py --mock` para ver el ciclo completo sin modelos, `python main.py --entrenar` para el ensayo-error medido del gimnasio. Si quieres tocarlo, los puntos de entrada claros son `mundo/` (añadir mundos nuevos: solo implementan la interfaz de firma, pasos y observación) y `organismo/consejo.py` (las voces). Y una advertencia que es también la prueba del diseño: `harness/` está **sellado** — modificar cualquier archivo congelado exige re-sello humano (revisar el diff y borrar `harness/integridad.json`). Ni contribuidores ni el propio organismo pueden saltarse eso. El roadmap se mueve en público, construyendo en abierto, semana a semana.

---

*IADN es software libre y descargable para todo el mundo. Corre en hardware normal, con modelos locales, a coste prácticamente cero — porque creo que la próxima generación de agentes no debería nacer solo en los centros de datos de tres empresas.*

*Esto no es un modelo. Es un organismo. Y los organismos crecen en público.*

**Bienvenidos a criar juntos.**
