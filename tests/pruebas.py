"""Pruebas del Examen 3: muestran ESPERADO vs OBTENIDO para cada caso.

Uso:
    python tests/pruebas.py

Se escribió como un script autónomo (sin pytest) para que se pueda leer y
ejecutar de corrido durante la sustentación, y para que la salida muestre de
forma explícita qué se esperaba y qué se obtuvo en cada comprobación.

Devuelve código de salida 0 si todo pasa, 1 si algo falla.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "app"))

from modelo_datos import ErrorDatos, ModeloDatos  # noqa: E402
from puente_nucleo import ErrorNucleo, PuenteNucleo  # noqa: E402

CSV_VERIFICACION = RAIZ / "data" / "caso_verificacion.csv"
CARPETA_INVALIDOS = RAIZ / "data" / "invalidos"

# Parámetros del caso obligatorio del enunciado.
DELTA_T = 1.0
TARIFA = 800.0


# ---------------------------------------------------------------------------
# Infraestructura de reporte
# ---------------------------------------------------------------------------


class Reporte:
    """Acumula el resultado de las comprobaciones y las imprime al vuelo."""

    def __init__(self) -> None:
        self.pasadas = 0
        self.fallidas = 0
        self._fallos: list[str] = []

    def titulo(self, numero: int, texto: str) -> None:
        print()
        print("=" * 78)
        print(f"CASO {numero}: {texto}")
        print("=" * 78)

    def nota(self, texto: str) -> None:
        print(f"  ~ {texto}")

    def comprobar(
        self, etiqueta: str, esperado, obtenido, tolerancia: float = 1e-9
    ) -> bool:
        """Compara esperado contra obtenido e imprime ambos valores."""
        correcto = _iguales(esperado, obtenido, tolerancia)

        marca = "OK   " if correcto else "FALLA"
        print(f"  [{marca}] {etiqueta}")
        print(f"          esperado: {_formatear(esperado)}")
        print(f"          obtenido: {_formatear(obtenido)}")

        if correcto:
            self.pasadas += 1
        else:
            self.fallidas += 1
            self._fallos.append(etiqueta)
        return correcto

    def comprobar_falla(self, etiqueta: str, funcion, excepciones) -> bool:
        """Comprueba que una operación inválida lance la excepción esperada."""
        nombres = (
            excepciones.__name__
            if isinstance(excepciones, type)
            else "/".join(e.__name__ for e in excepciones)
        )
        try:
            funcion()
        except excepciones as error:
            print(f"  [OK   ] {etiqueta}")
            print(f"          esperado: se rechaza con {nombres}")
            print(f"          obtenido: {type(error).__name__}: {_una_linea(error)}")
            self.pasadas += 1
            return True
        except Exception as error:  # noqa: BLE001 - queremos ver cualquier otra
            print(f"  [FALLA] {etiqueta}")
            print(f"          esperado: se rechaza con {nombres}")
            print(f"          obtenido: {type(error).__name__}: {_una_linea(error)}")
            self.fallidas += 1
            self._fallos.append(etiqueta)
            return False

        print(f"  [FALLA] {etiqueta}")
        print(f"          esperado: se rechaza con {nombres}")
        print("          obtenido: la operación fue aceptada sin error")
        self.fallidas += 1
        self._fallos.append(etiqueta)
        return False

    def resumen(self) -> int:
        total = self.pasadas + self.fallidas
        print()
        print("=" * 78)
        print(f"RESUMEN: {self.pasadas} de {total} comprobaciones correctas")
        if self.fallidas:
            print(f"         {self.fallidas} FALLARON:")
            for fallo in self._fallos:
                print(f"           - {fallo}")
        else:
            print("         Todas las comprobaciones pasaron.")
        print("=" * 78)
        return 1 if self.fallidas else 0


def _iguales(esperado, obtenido, tolerancia: float) -> bool:
    if isinstance(esperado, bool) or isinstance(obtenido, bool):
        return esperado == obtenido
    if isinstance(esperado, (int, float)) and isinstance(obtenido, (int, float)):
        return abs(float(esperado) - float(obtenido)) <= tolerancia
    if isinstance(esperado, (list, tuple)) and isinstance(obtenido, (list, tuple)):
        if len(esperado) != len(obtenido):
            return False
        return all(_iguales(e, o, tolerancia) for e, o in zip(esperado, obtenido))
    return esperado == obtenido


def _formatear(valor) -> str:
    if isinstance(valor, float):
        return f"{valor:g}"
    if isinstance(valor, (list, tuple)):
        return "[" + ", ".join(_formatear(v) for v in valor) + "]"
    return str(valor)


def _una_linea(error: Exception) -> str:
    texto = str(error).replace("\n", " ")
    return texto[:110] + ("..." if len(texto) > 110 else "")


# ---------------------------------------------------------------------------
# Utilidades compartidas
# ---------------------------------------------------------------------------


def modelo_cargado() -> ModeloDatos:
    modelo = ModeloDatos()
    modelo.cargar_csv(CSV_VERIFICACION)
    return modelo


def ejecutar_nucleo_crudo(argumentos: list[str]) -> subprocess.CompletedProcess:
    """Invoca el ejecutable directamente, para comprobar códigos de salida."""
    puente = PuenteNucleo()
    return subprocess.run(
        [str(puente.ruta), *argumentos],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )


def matriz_como_listas(submatriz) -> list[list[float]]:
    return [[float(v) for v in fila] for fila in submatriz]


# ---------------------------------------------------------------------------
# Casos
# ---------------------------------------------------------------------------


def caso_1_obligatorio(reporte: Reporte, puente: PuenteNucleo) -> None:
    reporte.titulo(1, "Caso obligatorio del enunciado - toda la tabla")
    reporte.nota(f"Archivo: {CSV_VERIFICACION.name}, Δt = {DELTA_T} h, c = {TARIFA}")

    modelo = modelo_cargado()
    reporte.comprobar("Dimensiones de la tabla", (4, 3), modelo.dimensiones())
    reporte.comprobar("Nombres de los equipos", ["A", "B", "C"], modelo.nombres_equipos)

    seleccion = modelo.seleccion_todo()
    resultado = puente.ejecutar(seleccion, DELTA_T, TARIFA)

    reporte.comprobar(
        "Energía por equipo [A, B, C] (kWh)",
        [0.4, 0.6, 0.2],
        resultado["energia_por_equipo_kwh"],
    )
    reporte.comprobar(
        "Energía total (kWh)", 1.2, resultado["energia_total_kwh"]
    )
    reporte.comprobar("Costo total (COP)", 960.0, resultado["costo_total_cop"])
    reporte.comprobar(
        "Potencia total por intervalo (W)",
        [300.0, 350.0, 400.0, 150.0],
        resultado["potencia_total_por_intervalo_w"],
    )


def caso_2_filas_columnas(reporte: Reporte, puente: PuenteNucleo) -> None:
    reporte.titulo(2, "Selección (a): listas explícitas de filas y columnas con np.ix_")
    reporte.nota("Filas [0, 2] x columnas [0, 2]")

    modelo = modelo_cargado()
    seleccion = modelo.seleccion_explicita([0, 2], [0, 2])

    reporte.comprobar(
        "Submatriz (W)", [[100.0, 0.0], [0.0, 100.0]], matriz_como_listas(seleccion.submatriz)
    )
    reporte.comprobar("Índices de fila", [0, 2], seleccion.indices_filas)
    reporte.comprobar("Índices de columna", [0, 2], seleccion.indices_columnas)
    reporte.comprobar("Equipos seleccionados", ["A", "C"], seleccion.nombres_equipos)

    resultado = puente.ejecutar(seleccion, DELTA_T, TARIFA)
    reporte.comprobar("Energía total (kWh)", 0.2, resultado["energia_total_kwh"])
    reporte.comprobar("Costo total (COP)", 160.0, resultado["costo_total_cop"])

    # np.ix_ conserva el orden pedido: invertir la lista invierte las filas.
    invertida = modelo.seleccion_explicita([2, 0], [0, 2])
    reporte.comprobar(
        "Orden conservado con filas [2, 0]",
        [[0.0, 100.0], [100.0, 0.0]],
        matriz_como_listas(invertida.submatriz),
    )


def caso_3_corte(reporte: Reporte, puente: PuenteNucleo) -> None:
    reporte.titulo(3, "Selección (b): corte inicio:fin:paso (fin excluido)")
    reporte.nota("Filas [0:4:2] x columnas [0:3:1]")

    modelo = modelo_cargado()
    seleccion = modelo.seleccion_corte(0, 4, 2, 0, 3, 1)

    reporte.comprobar("Filas que produce el corte", [0, 2], seleccion.indices_filas)
    reporte.comprobar(
        "Submatriz (W)",
        [[100.0, 200.0, 0.0], [0.0, 300.0, 100.0]],
        matriz_como_listas(seleccion.submatriz),
    )

    resultado = puente.ejecutar(seleccion, DELTA_T, TARIFA)
    # Filas 0 y 2 completas: (100+200+0) + (0+300+100) = 700 W*h = 0.7 kWh
    reporte.comprobar("Energía total (kWh)", 0.7, resultado["energia_total_kwh"])
    reporte.comprobar("Costo total (COP)", 560.0, resultado["costo_total_cop"])

    # Comprobaciones de los límites del corte.
    reporte.comprobar_falla(
        "Rechaza paso = 0", lambda: modelo.seleccion_corte(0, 4, 0, 0, 3, 1), ErrorDatos
    )
    reporte.comprobar_falla(
        "Rechaza paso negativo",
        lambda: modelo.seleccion_corte(0, 4, -1, 0, 3, 1),
        ErrorDatos,
    )
    reporte.comprobar_falla(
        "Rechaza fin fuera de rango (5 > 4 filas)",
        lambda: modelo.seleccion_corte(0, 5, 1, 0, 3, 1),
        ErrorDatos,
    )
    reporte.comprobar_falla(
        "Rechaza corte vacío (inicio = fin)",
        lambda: modelo.seleccion_corte(2, 2, 1, 0, 3, 1),
        ErrorDatos,
    )


def caso_4_mascara(reporte: Reporte, puente: PuenteNucleo) -> None:
    reporte.titulo(4, "Selección (c): máscara por umbral de potencia total")
    reporte.nota("Umbral 350 W sobre la matriz ORIGINAL, con todos los equipos")

    modelo = modelo_cargado()
    reporte.comprobar(
        "Potencia total de cada fila original (W)",
        [300.0, 350.0, 400.0, 150.0],
        [float(v) for v in modelo.potencia_por_intervalo_original()],
    )

    seleccion = modelo.seleccion_mascara(350.0, [0, 1, 2])
    reporte.comprobar("Filas que pasan el umbral", [1, 2], seleccion.indices_filas)

    resultado = puente.ejecutar(seleccion, DELTA_T, TARIFA)
    reporte.comprobar("Energía total (kWh)", 0.75, resultado["energia_total_kwh"])
    reporte.comprobar("Costo total (COP)", 600.0, resultado["costo_total_cop"])
    reporte.comprobar(
        "Potencia total por intervalo (W)",
        [350.0, 400.0],
        resultado["potencia_total_por_intervalo_w"],
    )

    reporte.comprobar_falla(
        "Rechaza umbral que no alcanza ninguna fila",
        lambda: modelo.seleccion_mascara(10000.0, [0, 1, 2]),
        ErrorDatos,
    )


def caso_5_comparacion(reporte: Reporte, puente: PuenteNucleo) -> None:
    reporte.titulo(5, "Comparación de dos selecciones")
    reporte.nota("A = filas [0,2] x columnas [0,2]   |   B = máscara 350 W")

    modelo = modelo_cargado()

    seleccion_a = modelo.seleccion_explicita([0, 2], [0, 2])
    resultado_a = puente.ejecutar(seleccion_a, DELTA_T, TARIFA)

    seleccion_b = modelo.seleccion_mascara(350.0, [0, 1, 2])
    resultado_b = puente.ejecutar(seleccion_b, DELTA_T, TARIFA)

    reporte.comprobar("A: filas", [0, 2], seleccion_a.indices_filas)
    reporte.comprobar("A: equipos", ["A", "C"], seleccion_a.nombres_equipos)
    reporte.comprobar("A: energía (kWh)", 0.2, resultado_a["energia_total_kwh"])
    reporte.comprobar("A: costo (COP)", 160.0, resultado_a["costo_total_cop"])

    reporte.comprobar("B: filas", [1, 2], seleccion_b.indices_filas)
    reporte.comprobar("B: equipos", ["A", "B", "C"], seleccion_b.nombres_equipos)
    reporte.comprobar("B: energía (kWh)", 0.75, resultado_b["energia_total_kwh"])
    reporte.comprobar("B: costo (COP)", 600.0, resultado_b["costo_total_cop"])

    diferencia_energia = (
        resultado_b["energia_total_kwh"] - resultado_a["energia_total_kwh"]
    )
    diferencia_costo = resultado_b["costo_total_cop"] - resultado_a["costo_total_cop"]
    reporte.comprobar("Diferencia de energía B - A (kWh)", 0.55, diferencia_energia)
    reporte.comprobar("Diferencia de costo B - A (COP)", 440.0, diferencia_costo)


def caso_6_un_solo_dato(reporte: Reporte, puente: PuenteNucleo) -> None:
    reporte.titulo(6, "Un solo dato: submatriz de 1 x 1")
    reporte.nota("Fila [0] x columna [0] = 100 W")

    modelo = modelo_cargado()
    seleccion = modelo.seleccion_explicita([0], [0])

    reporte.comprobar("Forma de la selección", (1, 1), seleccion.forma)
    reporte.comprobar(
        "Submatriz (W)", [[100.0]], matriz_como_listas(seleccion.submatriz)
    )

    resultado = puente.ejecutar(seleccion, DELTA_T, TARIFA)
    reporte.comprobar(
        "Energía por equipo (kWh)", [0.1], resultado["energia_por_equipo_kwh"]
    )
    reporte.comprobar("Energía total (kWh)", 0.1, resultado["energia_total_kwh"])
    reporte.comprobar("Costo total (COP)", 80.0, resultado["costo_total_cop"])
    reporte.comprobar(
        "Potencia total por intervalo (W)",
        [100.0],
        resultado["potencia_total_por_intervalo_w"],
    )


def caso_7_seleccion_vacia(reporte: Reporte) -> None:
    reporte.titulo(7, "Selecciones vacías")
    reporte.nota("Deben rechazarse antes de llamar al núcleo, con mensaje claro")

    modelo = modelo_cargado()

    reporte.comprobar_falla(
        "Rechaza lista de filas vacía",
        lambda: modelo.seleccion_explicita([], [0, 1, 2]),
        ErrorDatos,
    )
    reporte.comprobar_falla(
        "Rechaza lista de columnas vacía",
        lambda: modelo.seleccion_explicita([0, 1], []),
        ErrorDatos,
    )
    reporte.comprobar_falla(
        "Rechaza índice de fila fuera de rango",
        lambda: modelo.seleccion_explicita([0, 99], [0]),
        ErrorDatos,
    )
    reporte.comprobar_falla(
        "Rechaza índice de columna negativo",
        lambda: modelo.seleccion_explicita([0], [-1]),
        ErrorDatos,
    )
    reporte.comprobar_falla(
        "Rechaza índice no entero",
        lambda: modelo.seleccion_explicita([0], ["x"]),
        ErrorDatos,
    )


def caso_8_entradas_invalidas(reporte: Reporte) -> None:
    reporte.titulo(8, "Entradas inválidas: código de salida del núcleo y validación en Python")
    reporte.nota("Códigos: 1 uso, 2 entrada/parseo, 3 validación de dominio")

    # --- 8.a El núcleo rechaza cada archivo inválido con el código correcto ---
    casos_nucleo = [
        ("CSV vacío", [str(CARPETA_INVALIDOS / "vacio.csv"), "--dt", "1", "--tarifa", "800"], 3),
        ("CSV no rectangular", [str(CARPETA_INVALIDOS / "no_rectangular.csv"), "--dt", "1", "--tarifa", "800"], 3),
        ("CSV con texto no numérico", [str(CARPETA_INVALIDOS / "no_numerico.csv"), "--dt", "1", "--tarifa", "800"], 2),
        ("CSV con potencia negativa", [str(CARPETA_INVALIDOS / "negativo.csv"), "--dt", "1", "--tarifa", "800"], 3),
        ("Δt igual a cero", [str(CSV_VERIFICACION), "--dt", "0", "--tarifa", "800"], 3),
        ("Δt negativo", [str(CSV_VERIFICACION), "--dt", "-2", "--tarifa", "800"], 3),
        ("Tarifa negativa", [str(CSV_VERIFICACION), "--dt", "1", "--tarifa", "-50"], 3),
        ("Falta Δt", [str(CSV_VERIFICACION), "--tarifa", "800"], 1),
        ("Falta la tarifa", [str(CSV_VERIFICACION), "--dt", "1"], 1),
        ("Archivo inexistente", [str(CARPETA_INVALIDOS / "no_existe.csv"), "--dt", "1", "--tarifa", "800"], 2),
        ("Extensión no soportada", [str(RAIZ / "README.md"), "--dt", "1", "--tarifa", "800"], 1),
        ("Sin argumentos", [], 1),
    ]

    for etiqueta, argumentos, codigo_esperado in casos_nucleo:
        completado = ejecutar_nucleo_crudo(argumentos)
        reporte.comprobar(
            f"Código de salida - {etiqueta}", codigo_esperado, completado.returncode
        )
        mensaje = (completado.stderr or "").strip().replace("\n", " ")
        if mensaje:
            reporte.nota(f"mensaje del núcleo: {mensaje[:100]}")

    # --- 8.b Valores no finitos: JSON con un número que desborda a infinito ---
    print()
    reporte.nota("Potencia no finita (1e999 se lee como infinito)")
    entrada_infinita = {
        "delta_t_horas": 1.0,
        "tarifa_cop_kwh": 800.0,
        "potencias_w": [[100.0, 1e999]],
    }
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", delete=False, encoding="utf-8"
    ) as archivo:
        # json.dump escribiría "Infinity", que no es JSON válido; se escribe el
        # literal 1e999 a propósito para que el núcleo lo lea como infinito.
        archivo.write(
            '{"delta_t_horas": 1.0, "tarifa_cop_kwh": 800.0, '
            '"potencias_w": [[100.0, 1e999]]}'
        )
        ruta_infinita = archivo.name
    try:
        completado = ejecutar_nucleo_crudo([ruta_infinita])
        reporte.comprobar(
            "Código de salida - potencia infinita", 3, completado.returncode
        )
    finally:
        Path(ruta_infinita).unlink(missing_ok=True)

    # --- 8.c JSON mal formado ---
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", delete=False, encoding="utf-8"
    ) as archivo:
        archivo.write('{"potencias_w": [[1, 2],, ]}')
        ruta_mala = archivo.name
    try:
        completado = ejecutar_nucleo_crudo([ruta_mala])
        reporte.comprobar("Código de salida - JSON mal formado", 2, completado.returncode)
    finally:
        Path(ruta_mala).unlink(missing_ok=True)

    # --- 8.d La capa Python rechaza los mismos archivos antes de llamar al núcleo ---
    print()
    reporte.nota("La validación de Python rechaza los mismos archivos")
    for nombre in ("vacio.csv", "no_rectangular.csv", "no_numerico.csv", "negativo.csv"):
        reporte.comprobar_falla(
            f"ModeloDatos rechaza {nombre}",
            lambda n=nombre: ModeloDatos().cargar_csv(CARPETA_INVALIDOS / n),
            ErrorDatos,
        )
    reporte.comprobar_falla(
        "ModeloDatos rechaza un archivo inexistente",
        lambda: ModeloDatos().cargar_csv(CARPETA_INVALIDOS / "no_existe.csv"),
        ErrorDatos,
    )

    # --- 8.e El puente traduce el fallo del núcleo a una excepción de Python ---
    print()
    reporte.nota("El puente convierte el código de salida en ErrorNucleo")
    modelo = modelo_cargado()
    seleccion = modelo.seleccion_todo()
    puente = PuenteNucleo()
    reporte.comprobar_falla(
        "PuenteNucleo propaga Δt = 0 como ErrorNucleo",
        lambda: puente.ejecutar(seleccion, 0.0, TARIFA),
        ErrorNucleo,
    )
    reporte.comprobar_falla(
        "PuenteNucleo propaga tarifa negativa como ErrorNucleo",
        lambda: puente.ejecutar(seleccion, DELTA_T, -1.0),
        ErrorNucleo,
    )


# ---------------------------------------------------------------------------
# Programa principal
# ---------------------------------------------------------------------------


def main() -> int:
    print("PRUEBAS DEL EXAMEN 3 - Energía y costo eléctrico")
    print(f"Raíz del proyecto: {RAIZ}")

    puente = PuenteNucleo()
    print(f"Núcleo C++:        {puente.ruta}")
    if not puente.disponible:
        print()
        print("ERROR: el núcleo no está compilado. Ejecute:")
        print("  cd core")
        print("  mingw32-make")
        return 1

    # Comprobación de humo: el núcleo responde y entiende el formato JSON.
    comprobacion = ejecutar_nucleo_crudo(["--help"])
    if comprobacion.returncode != 0:
        print("ERROR: el núcleo no respondió correctamente a --help.")
        return 1

    reporte = Reporte()
    caso_1_obligatorio(reporte, puente)
    caso_2_filas_columnas(reporte, puente)
    caso_3_corte(reporte, puente)
    caso_4_mascara(reporte, puente)
    caso_5_comparacion(reporte, puente)
    caso_6_un_solo_dato(reporte, puente)
    caso_7_seleccion_vacia(reporte)
    caso_8_entradas_invalidas(reporte)
    return reporte.resumen()


if __name__ == "__main__":
    sys.exit(main())
