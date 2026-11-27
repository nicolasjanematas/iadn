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
| **Corteza cerebral** | El consejo interno | Siete voces especializadas que deliberan lo nuevo: Perceptor, Bibliotecario, Planificador, Simulador, Evaluador de riesgo, Guardián y Árbitro |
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

Cuando llegue el código, las primeras issues estarán etiquetadas y el camino será claro: primero el esqueleto mínimo donde el organismo aprenda su primera habilidad ante la cámara, luego el sueño, luego todo lo demás. El roadmap está en el repositorio y se moverá en público, construyendo en abierto, semana a semana.

---

*IADN es software libre y descargable para todo el mundo. Corre en hardware normal, con modelos locales, a coste prácticamente cero — porque creo que la próxima generación de agentes no debería nacer solo en los centros de datos de tres empresas.*

*Esto no es un modelo. Es un organismo. Y los organismos crecen en público.*

**Bienvenidos a criar juntos.**
