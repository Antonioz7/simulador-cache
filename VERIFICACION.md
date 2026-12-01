# Notas de verificación

Se usó Python 3.14.3. Todos los comandos se ejecutan desde esta carpeta.
Cada simulación empieza con la caché vacía. La configuración base es de 64 B,
bloques de 16 B y dos vías. Los números de bloque y de vía empiezan en cero.

## Bloque 1

`python -B -m unittest -v test_b1` pasó las tres pruebas. Para los pares
(dirección, PC) (0x00, 1), (0x0F, 2), (0x10, 1), se esperaba y se observó
F, H, F en los conjuntos 0, 0, 1, siempre en la vía 0 y sin víctimas.
También coincidieron las cinco descomposiciones de dirección de la guía.
Los generadores son deterministas y se probaron en las tres geometrías aprobadas.

## Bloques 2 y 3

`python -B -m unittest -v test_b1 test_b2` comprobó las tres políticas
contra las cuatro trazas. Para repetir las comprobaciones de tasas y el control
de una vía se añade `test_b3` al comando.

| Símbolo | Dirección | PC | Bloque | Conjunto con dos vías |
|---|---:|---:|---:|---:|
| A | 0x00 | 1 | 0 | 0 |
| B | 0x20 | 2 | 2 | 0 |
| C | 0x40 | 3 | 4 | 0 |
| D | 0x10 | 4 | 1 | 1 |

Las siguientes secuencias esperadas coincidieron con las observadas acceso por acceso.
H indica acierto, F indica fallo y el paréntesis identifica el bloque desalojado.

| Accesos | FIFO | LRU | Belady/MIN |
|---|---|---|---|
| ABACA | F F H F(A) F(B) | F F H F(B) H | F F H F(B) H |
| ABCAB | F F F(A) F(B) F(C) | F F F(A) F(B) F(C) | F F F(B) H F(A) |
| ABC | F F F(A) | F F F(A) | F F F(A) |
| DABCD | F F F F(A) H | F F F F(A) H | F F F F(A) H |

En ABACA, las tasas fueron 1/5, 2/5 y 2/5. En cada caso, el número de
aciertos más el de fallos dio la longitud de la traza. Con una vía, B pasó
al conjunto 2 y las tres políticas dieron F F H F(A) F(C). Al sustituir la
última A de ABCA por 0x0F@4, MIN mantuvo F F F(B) H.

## Bloque 4

`python -B -m unittest discover -v` ejecutó las 15 pruebas, incluidas las de
los bloques anteriores. Se usó la configuración base salvo en el control de
una vía. En la tabla, los PC son los de la tabla anterior salvo cuando aparecen
explícitos con @. Todos los eventos esperados coincidieron con los observados.

| Caso | Traza o condición | Resultado esperado y observado |
|---|---|---|
| Etiquetas | Entrenar A@1 B@2 C@3 A@4 | F F F(B) H. Al entrar C, A aportó 1 a P1 y B aportó 0 a P2. |
| PC de inserción | Entrenar A@1 A@4 B@2 C@3 A@5 | F H F F(B) H. Las dos etiquetas siguieron siendo de P1 y P2. |
| Frecuencias | Entrenar ABCAB | P1 recibió 1 y 0, con puntuación 0,5. P2 obtuvo 0 y P3 obtuvo 1. |
| Prioridad sobre LRU | Evaluar BABC con P1 = 1 y P2 = 0 | F F H F(B). B era el más reciente. |
| PC desconocidos | Evaluar ABAC con tabla vacía | Ambos residentes puntuaron 0,5. F F H F(B). |
| Doble empate | B en vía 0, A en vía 1, ambas con último uso 8 y puntuación 0,5 | Salió B por la vía 0. |
| Control de una vía | Entrenar ABCA y evaluar ABACA | Las cuatro políticas dieron F F H F(A) F(C), con idénticos registros. |

**Aislamiento de las etiquetas.** Con entrenamiento ABC, se repitió el corte
en la posición 3 cambiando la evaluación de A a B. Ambos entrenamientos dieron
F F F(A), etiquetas P1 = 0 y P2 = 1 y puntuaciones 0 y 1. En la ejecución
de control, MIN sobre ABCA desalojó B en la tercera posición y MIN sobre ABCB
desalojó A. Así se comprobó que el sufijo podía revelar una fuga.

**Aislamiento de las decisiones.** Se congeló un único modelo entrenado con
ABCA y se evaluaron BABCA y BABCB desde cachés vacías. Los cuatro eventos del
inicio común fueron idénticos, F F H F(B), incluidas las vías. El quinto
acceso dio H en la primera traza y F(C) en la segunda. MIN de referencia sí
cambió su víctima en el cuarto acceso, B en la primera traza y A en la segunda.

**Correcciones.** Todas las comparaciones coincidieron en la primera ejecución
de cada bloque. Se mantuvieron los resultados calculados a mano.

## Ejecutar el simulador

Con Python 3.10 o posterior, el siguiente ejemplo entrena con cuatro accesos
y evalúa los cuatro restantes. La salida muestra las etiquetas, las
puntuaciones y una fila por acceso y política. La víctima se expresa como
número de bloque. Los accesos se numeran desde 1 dentro de cada tramo.

```powershell
python simulador.py --accesos 0@1 32@2 64@3 0@4 32@2 0@1 32@2 64@3 --entrenamiento 4
```

Para reproducir una traza generada se eligen patrón, longitud, corte y
geometría. Los tres patrones son deterministas. `secuencial` lee bytes
consecutivos desde cero. `reutilizacion` repite los bloques 0, 1, 0.
`conflictos` recorre un bloque más que el número de vías, todos del conjunto 0.

```powershell
python simulador.py --traza conflictos --longitud 12 --entrenamiento 6 --capacidad 128 --bloque 16 --vias 2
```

## Bloque 5. Experimentos

Desde esta carpeta, ejecuta las regresiones y genera la comparación. Para las
gráficas se usó Matplotlib 3.10.8. Si falta la dependencia, se instala con
`python -m pip install matplotlib==3.10.8`.

```powershell
python -B -m unittest discover -v
python -B experimentos.py
```

La matriz cruza tres patrones con las tres configuraciones aprobadas y cuatro
políticas. Se fijaron 1536 accesos por caso para que cada mitad de 768 cubra
ciclos completos de los patrones y, en el recorrido secuencial, bloques completos.
Los accesos 1 a 768 entrenan un modelo por caso. Los accesos 769 a 1536
evalúan las cuatro políticas, cada una desde caché vacía. La tasa usa solo
esos últimos 768 accesos. Las trazas son deterministas.

Para el patrón de conflictos, el generador adapta las direcciones a la
geometría de la caché. Con dos vías y 64 B recorre 0, 32 y 64 B. Con dos vías
y 128 B recorre 0, 64 y 128 B. Ambas secuencias hacen competir tres bloques
en el conjunto 0. Cada política recibe exactamente los mismos pares de
dirección y PC dentro de cada caso.

| Patrón y configuración | FIFO | LRU | Belady/MIN | Inspirado en Hawkeye |
|---|---:|---:|---:|---:|
| Secuencial, tres configuraciones | 720 | 720 | 720 | 720 |
| Reutilización, tres configuraciones | 766 | 766 | 766 | 766 |
| Conflictos, 64 B de una vía | 0 | 0 | 0 | 0 |
| Conflictos, 64 B o 128 B de dos vías | 0 | 0 | 383 | 255 |

La tabla muestra aciertos sobre 768. En el recorrido secuencial se leyó un
bloque nuevo cada 16 accesos. En reutilización solo falló la primera lectura
de cada uno de los dos bloques.

El ejecutor comprueba que ninguna política supere el número de aciertos de
MIN y que, con una vía, las cuatro produzcan eventos idénticos, incluidas las
víctimas. Como control de aislamiento, en cada caso sustituye los últimos 384
accesos por repeticiones del acceso anterior. Comprueba que el entrenamiento
completo, las etiquetas y las puntuaciones coincidan y que los 384 eventos
comunes del predictor sean idénticos. Las regresiones del bloque 4 incluyen
un caso en que cambiar el futuro sí cambia la víctima de MIN de referencia.

La carpeta `bloque5` contiene los siguientes resultados.

| Archivo | Contenido |
|---|---|
| `tasas.csv` | 36 corridas con geometría, tamaños de ambos tramos, aciertos, fallos y porcentaje. |
| `trazas.csv` | Pares de dirección en bytes y PC, en orden, con su configuración y tramo. |
| `modelos.csv` | Ejemplos de entrenamiento por PC, líneas conservadas y puntuación congelada. Cero ejemplos implica 0,5. |
| `tasas.png` | Tres gráficas comparativas con una escala común de 0 a 100 %. |
