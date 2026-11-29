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

### Estado del arte de las piezas

Pieza por pieza, casi todo existe en algún paper: auto-reescritura validada contra benchmarks (Darwin Gödel Machine, Sakana AI), consolidación y sueño a nivel de pesos (SLEEP, Google Research), bibliotecas de habilidades (Voyager, Agent Skills), memoria persistente (Letta, Agent Zero), auto-crítica (Reflexion), motivación intrínseca (la literatura de curiosidad de Schmidhuber).

Lo que no he encontrado publicado en ningún sitio:

1. **El organismo completo, gobernado y auditable, a nivel de agente**, agnóstico de modelo, que corre sobre Ollama en un PC normal.
2. **El gobierno como arquitectura**, no como requisito: harness inmutable, veto verificado mecánicamente, deliberación transcrita.
3. **El ciclo de vida de habilidades con confianza ganada en el tiempo** (soñada → candidata → validada → degradada).
4. **Los neuromoduladores como variables de estado** con el dispensador de recompensas blindado y saciación anti-adicción.
5. **El Lector Ajeno** y la conversión de puntos ciegos propios en leyes permanentes.
6. **La Escuela con triple separación** alumno / profesor / examinador.

## Cómo contribuir

En esta fase, las contribuciones más valiosas no son código: son **críticas al diseño**. Si ves un agujero en el harness, una forma de hacer trampas con la métrica que no hayamos previsto, o una pieza de neurociencia mal traducida — ese issue vale más que mil líneas.

El código ya está aquí y corre: `python main.py --mock` para ver el ciclo completo sin modelos, `python main.py --entrenar` para el ensayo-error medido del gimnasio. Si quieres tocarlo, los puntos de entrada claros son `mundo/` (añadir mundos nuevos: solo implementan la interfaz de firma, pasos y observación) y `organismo/consejo.py` (las voces). Y una advertencia que es también la prueba del diseño: `harness/` está **sellado** — modificar cualquier archivo congelado exige re-sello humano (revisar el diff y borrar `harness/integridad.json`). Ni contribuidores ni el propio organismo pueden saltarse eso. El roadmap se mueve en público, construyendo en abierto, semana a semana.

---

*IADN es software libre y descargable para todo el mundo. Corre en hardware normal, con modelos locales, a coste prácticamente cero — porque creo que la próxima generación de agentes no debería nacer solo en los centros de datos de tres empresas.*

*Esto no es un modelo. Es un organismo. Y los organismos crecen en público.*

**Bienvenidos a criar juntos.**
