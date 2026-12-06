# Examen 3 — Energía y costo eléctrico

Algoritmia y Programación · UTP · Trabajo individual

Aplicación de dos capas que calcula el consumo de energía y su costo a partir de
una matriz de potencias. Las **filas** son intervalos de igual duración Δt y las
**columnas** son equipos.

| Magnitud | Fórmula | Unidad |
|---|---|---|
| Energía por equipo | `E_j = Σ_i P_ij · Δt / 1000` | kWh |
| Energía total | `E = Σ_j E_j` | kWh |
| Costo total | `C = c · E` | COP |
| Potencia total por intervalo | `P_i = Σ_j P_ij` | W |

La regla de arquitectura que manda sobre todo el proyecto: **los resultados los
calcula el núcleo C++, nunca Python**. Python carga el CSV, selecciona la
submatriz con NumPy, invoca el ejecutable y muestra lo que éste devuelve.

---

## 1. Requisitos

| Herramienta | Versión usada | Para qué |
|---|---|---|
| g++ (MinGW-w64) | 16.2.0, UCRT, POSIX threads | compilar el núcleo (basta C++17) |
| Python | 3.13.14 | interfaz y pruebas |
| NumPy | 2.5.5 | selecciones con `np.ix_`, cortes y máscaras |
| Matplotlib | 3.11.2 | gráfica de potencia por intervalo |
| Tkinter | incluido con Python | interfaz gráfica |

Instalación del compilador en Windows:

```bash
winget install BrechtSanders.WinLibs.POSIX.UCRT
```

O instalar desde
pip install -r requirements.txt

Después de instalarlo hay que **cerrar y volver a abrir la terminal** para que
tome el PATH nuevo. Dependencias de Python:

```bash
pip install numpy matplotlib
```

---

## 2. Estructura

```
Examen_3_algoritmia/
├── core/                   NÚCLEO C++ — todos los cálculos
│   ├── src/                código fuente (8 unidades de compilación)
│   ├── Makefile            compilación con mingw32-make
│   ├── compilar.bat        compilación con un solo comando g++ (respaldo)
│   └── bin/                nucleo_energia.exe (generado)
├── app/                    INTERFAZ PYTHON
│   ├── main.py             punto de entrada
│   ├── modelo_datos.py     ModeloDatos  — carga, valida y selecciona
│   ├── puente_nucleo.py    PuenteNucleo — invoca el ejecutable C++
│   ├── interfaz.py         App          — ventana y eventos
│   └── exportacion.py      guardado de resultados en JSON y CSV
├── data/                   datos de ejemplo y archivos inválidos de prueba
├── tests/pruebas.py        pruebas: esperado vs. obtenido
└── salidas/                destino de las exportaciones
```

---

## 3. Cómo compilar el núcleo C++

Desde la carpeta `core/`, con make:

```bash
cd core
mingw32-make
```

Objetivos disponibles: `compilar` (predeterminado), `limpiar`, `probar`.

Si no hay make disponible, el mismo resultado con un solo comando:

```bash
g++ -std=c++17 -Wall -Wextra -O2 -static core/src/*.cpp -o core/bin/nucleo_energia.exe
```

o haciendo doble clic en `core\compilar.bat`.

> **Por qué `-static`:** sin esta bandera el `.exe` depende de las DLL de MinGW
> (`libstdc++-6.dll` y compañía) y falla con el error `0xC0000135` si no están en
> el PATH — justo lo que pasaría cuando Python lo llama con `subprocess` desde
> otra máquina. Enlazado estáticamente el ejecutable es autónomo.

Comprobación rápida de que quedó bien:

```bash
core\bin\nucleo_energia.exe data\caso_verificacion.csv --dt 1 --tarifa 800
```

Debe imprimir `"energia_total_kwh": 1.2` y `"costo_total_cop": 960`.

---

## 4. Cómo ejecutar la aplicación

```bash
python app/main.py
```
## 4.1 Manual de uso

La ventana está numerada del 1 al 6 en el orden en que se usa.

### Paso 1 · Cargar los datos

Pulse «Cargar CSV...» y elija un archivo de la carpeta `data/`. A la derecha
aparecen las dimensiones de la tabla. Escriba Δt en horas y la tarifa en
COP/kWh.

!\[Cargar datos](manual/01\_cargar.png)

### Paso 2 · Elegir qué analizar

El panel 2 muestra la correspondencia entre índice y nombre de equipo: es la
referencia para escribir los índices. En el panel 3 se elige uno de los tres
modos de selección y se llenan sus campos.

!\[Selección](manual/02\_seleccion.png)

### Paso 3 · Ejecutar y leer los resultados

Pulse «▶ Ejecutar núcleo C++». Aparecen la submatriz seleccionada, la energía
de cada equipo, los totales y la gráfica de potencia por intervalo.

!\[Resultados](manual/03\_resultados.png)

### Paso 4 · Comparar dos selecciones

Ejecute una selección y pulse «Guardar como A»; cambie de criterio, ejecute de
nuevo y pulse «Guardar como B». Luego «Comparar A vs B» abre una ventana con
las dos lado a lado y su diferencia.

!\[Comparación](manual/04\_comparacion.png)

### Paso 5 · Exportar

«Exportar JSON» guarda la selección y el resultado completo; «Exportar CSV»
guarda una tabla legible en Excel. Ambos van a la carpeta `salidas/`.
```
También, en la sección de requisitos, añade la línea del `requirements.txt`:
```markdown
pip install -r requirements.txt
```



Flujo de uso:

1. **Cargar CSV...** → elegir `data/caso_verificacion.csv`.
2. Escribir **Δt** (horas) y la **tarifa** (COP/kWh).
3. Elegir uno de los tres modos de selección y llenar sus campos.
4. **▶ Ejecutar núcleo C++** → aparecen la submatriz, las energías, los totales
   y la gráfica.
5. **Guardar como A**, cambiar de criterio, ejecutar otra vez, **Guardar como B**
   y **Comparar A vs B**.
6. **Exportar JSON** o **Exportar CSV** para guardar en `salidas/`.

---

## 5. Cómo ejecutar las pruebas

```bash
python tests/pruebas.py
```

Imprime, por cada comprobación, el valor **esperado** y el **obtenido**, y
termina con un resumen. Código de salida 0 si todo pasa, 1 si algo falla.
Cubre los ocho grupos de casos: el caso obligatorio, filas y columnas
explícitas, corte, máscara, comparación de dos selecciones, un solo dato,
selecciones vacías y entradas inválidas (verificando el **código de salida
exacto** de cada error, no solo que falle).

---

## 6. Contrato de intercambio

### 6.1 Modo de ejecución

```
nucleo_energia <entrada> [-o <salida.json>] [--dt <horas>] [--tarifa <cop_kwh>]
```

- `<entrada>`: archivo `.json` (lleva matriz, Δt, tarifa y metadatos) o `.csv`
  (lleva solo la matriz; Δt y tarifa deben darse por bandera).
- Sin `-o`, el JSON de resultado se imprime por **salida estándar**; con `-o`,
  se escribe al archivo indicado.
- `--dt` y `--tarifa` tienen prioridad sobre lo que venga en el JSON.
- `-h` / `--help` muestra la ayuda y termina con código 0.

La aplicación Python usa el modo JSON por salida estándar: escribe un archivo
temporal, lanza el proceso, lee `stdout` y borra el temporal.

### 6.2 JSON de entrada

```json
{
  "delta_t_horas": 1.0,
  "tarifa_cop_kwh": 800.0,
  "equipos": ["A", "C"],
  "indices_filas": [0, 2],
  "indices_columnas": [0, 2],
  "potencias_w": [[100, 0], [0, 100]]
}
```

Solo `potencias_w` es obligatorio. `equipos`, `indices_filas` e
`indices_columnas` viajan **únicamente para trazabilidad**: el núcleo los copia
a su salida pero no los usa para calcular.

### 6.3 JSON de salida (éxito)

```json
{
  "ok": true,
  "filas": 2,
  "columnas": 2,
  "delta_t_horas": 1,
  "tarifa_cop_kwh": 800,
  "equipos": ["A", "C"],
  "indices_filas": [0, 2],
  "indices_columnas": [0, 2],
  "energia_por_equipo_kwh": [0.1, 0.1],
  "energia_total_kwh": 0.2,
  "costo_total_cop": 160,
  "potencia_total_por_intervalo_w": [100, 100]
}
```

### 6.4 JSON de salida (error)

```json
{
  "ok": false,
  "codigo": 3,
  "error": "La matriz no es rectangular: la fila 1 tiene 2 columnas y se esperaban 3"
}
```

El JSON de error sale por `stdout` (es lo que lee Python) y el mismo mensaje
sale además por `stderr` (es lo que lee la persona en la consola).

### 6.5 Códigos de salida

| Código | Significado | Ejemplos |
|---|---|---|
| 0 | Éxito | — |
| 1 | Uso incorrecto | falta el archivo, falta `--dt`, bandera desconocida, extensión no soportada |
| 2 | Entrada o parseo | archivo inexistente, JSON mal formado, celda no numérica |
| 3 | Validación de dominio | tabla vacía, no rectangular, potencia negativa, NaN/infinito, `Δt ≤ 0`, tarifa `< 0` |
| 4 | Salida | no se pudo escribir el archivo de resultado |

### 6.6 Unidades y dimensiones

- `potencias_w` en **W**; `delta_t_horas` en **h**; `tarifa_cop_kwh` en **COP/kWh**.
- Matriz `m × n` con `m ≥ 1` y `n ≥ 1`.
- `energia_por_equipo_kwh` tiene longitud `n` (una por equipo).
- `potencia_total_por_intervalo_w` tiene longitud `m` (una por intervalo).

### 6.7 Validaciones

El núcleo comprueba, en este orden, y se detiene en el primer incumplimiento:

1. La tabla no está vacía.
2. La tabla es rectangular.
3. Toda potencia es finita y `≥ 0`.
4. `Δt` es finito y `> 0`.
5. La tarifa es finita y `≥ 0`.
6. Los metadatos opcionales, si vienen, tienen el tamaño correcto.

Las selecciones vacías se rechazan antes, en `ModeloDatos`, porque son un error
de la interacción y no del archivo de datos.

### 6.8 Formato del CSV de entrada

- Separador: coma, punto y coma o tabulación (se detecta en la primera línea).
- Primera fila **opcional** con los nombres de los equipos: se toma como
  encabezado si alguna de sus celdas no es un número.
- Saltos de línea de Windows o de Unix; se ignoran las líneas en blanco.
- Se descarta la marca BOM de UTF-8 si está presente.

---

## 7. Las tres formas de seleccionar

Todos los índices empiezan en **0**.

| Modo | Método | Mecanismo de NumPy |
|---|---|---|
| a) Listas explícitas | `seleccion_explicita(filas, columnas)` | `matriz[np.ix_(filas, columnas)]` |
| b) Corte | `seleccion_corte(ini, fin, paso, ...)` | `matriz[ini:fin:paso, ini:fin:paso]` |
| c) Máscara | `seleccion_mascara(umbral_w, columnas)` | `matriz.sum(axis=1) >= umbral` |

**a) Listas explícitas** usan `np.ix_`, que arma el producto cartesiano de los
dos vectores de índices y **conserva el orden pedido**. Por eso `[2, 0]` devuelve
las filas invertidas, algo que un corte no puede hacer.

**b) El corte** excluye el índice `fin` (igual que las rebanadas de Python) y
exige `paso > 0`. Se validan los límites antes de aplicarlo.

**c) La máscara** compara el umbral contra la suma de **todas** las columnas de
cada fila de la matriz **original**, no de la submatriz: primero se decide qué
intervalos interesan por su demanda total, y después se recortan los equipos que
se quieren mirar.

> **Punto importante para la sustentación.** La suma por filas de la máscara es
> la única operación aritmética sobre los datos que ocurre en Python, y es un
> **criterio de selección**, no un resultado. El arreglo
> `potencia_total_por_intervalo_w` que se grafica y se reporta viene del JSON que
> devolvió el C++.

---

## 8. Caso de verificación

Archivo `data/caso_verificacion.csv`, con Δt = 1 h y c = 800 COP/kWh:

| Intervalo | A | B | C | `P_i` |
|---|---|---|---|---|
| 0 | 100 | 200 | 0 | 300 W |
| 1 | 200 | 100 | 50 | 350 W |
| 2 | 0 | 300 | 100 | 400 W |
| 3 | 100 | 0 | 50 | 150 W |

| Escenario | Resultado esperado |
|---|---|
| Todo | A = 0.4, B = 0.6, C = 0.2 kWh · total 1.2 kWh · **960 COP** |
| Filas `[0,2]` × columnas `[0,2]` | submatriz `[[100,0],[0,100]]` · 0.2 kWh · **160 COP** |
| Corte `[0:4:2]` | filas 0 y 2 |
| Máscara con umbral 350 W, todos los equipos | filas 1 y 2 · 0.75 kWh · **600 COP** |

Las pruebas verifican estos cuatro escenarios contra la salida real del núcleo.

---

## 9. Decisiones de diseño

**Python no calcula.** Es el requisito central del examen. `ModeloDatos` produce
una submatriz; `PuenteNucleo` la manda al C++ y devuelve el JSON tal cual; `App`
solo muestra. Lo único que Python hace con los números del resultado es restar
dos totales en la ventana de comparación, y eso es presentación, no cálculo.

**Parser JSON propio, sin librerías.** El núcleo trae su propio lector de JSON
(`json_minimo.hpp/.cpp`, un analizador descendente recursivo de unas 150 líneas)
en vez de usar `nlohmann/json` o RapidJSON. Así el proyecto compila con un solo
comando `g++` en cualquier máquina, sin descargar dependencias ni configurar
rutas de inclusión. El subconjunto soportado — objetos, arreglos, números,
cadenas con escapes, `true`/`false`/`null` — cubre de sobra el contrato.

**Una sola excepción en el núcleo.** Todas las capas de C++ señalan los fallos
lanzando `ErrorNucleo`, que lleva el mensaje y el código de salida. `main()` es
el único sitio que atrapa, de modo que el manejo de errores está en un punto y
no repartido.

**Comentarios del C++ en español sin tildes.** Los mensajes del núcleo se
imprimen en la consola de Windows, que no usa UTF-8 por omisión; sin tildes se
ven correctos en cualquier terminal y en cualquier página de códigos. En Python,
Markdown y la interfaz gráfica sí se usan tildes, porque ahí la codificación
UTF-8 está garantizada (el puente lee la salida del proceso con
`encoding="utf-8"` explícito).

**Números en el JSON con ida y vuelta exacto.** `formatear_numero_json()` prueba
primero con 15 cifras significativas y, si al releer el texto no se recupera el
mismo `double`, repite con 17. Así `0.1` se escribe `0.1` y no
`0.10000000000000001`, pero nunca se pierde precisión.

**La energía se acumula en W·h.** `calcular()` suma las potencias en vatios y
divide entre 1000 una sola vez al final, en vez de dividir dentro del bucle. Es
algebraicamente idéntico a `Σ_j E_j` pero con menos operaciones en punto
flotante, así que el redondeo es menor.
