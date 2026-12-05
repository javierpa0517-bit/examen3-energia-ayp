"""Carga, validación y selección de la matriz de potencias.

Responsabilidad de esta capa: entregar al núcleo C++ una submatriz **válida**.

Aquí NO se calcula energía, ni costo, ni la potencia total que se reporta al
usuario: eso es responsabilidad exclusiva del núcleo C++ (ver
``puente_nucleo.PuenteNucleo``).

La única suma que aparece en este archivo es la de :meth:`ModeloDatos.
seleccion_mascara`, y es un **criterio de selección** aplicado sobre la matriz
original para decidir qué filas pasan el umbral — no es un resultado que se
muestre. El arreglo de potencia por intervalo que se grafica viene del JSON que
devuelve el ejecutable.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np


class ErrorDatos(Exception):
    """Problema con el archivo de datos o con los parámetros de una selección."""


@dataclass(frozen=True)
class Seleccion:
    """Una submatriz elegida por el usuario, lista para enviarse al núcleo.

    Atributos:
        submatriz: arreglo 2-D de float64 con las potencias en W.
        indices_filas: índices de las filas en la matriz **original**.
        indices_columnas: índices de las columnas en la matriz **original**.
        nombres_equipos: nombres de los equipos de las columnas seleccionadas.
        descripcion: texto legible del criterio usado, para mostrar y exportar.
    """

    submatriz: np.ndarray
    indices_filas: list[int]
    indices_columnas: list[int]
    nombres_equipos: list[str]
    descripcion: str

    @property
    def forma(self) -> tuple[int, int]:
        return (len(self.indices_filas), len(self.indices_columnas))


class ModeloDatos:
    """Mantiene la matriz original y produce selecciones sobre ella."""

    def __init__(self) -> None:
        self._matriz: np.ndarray | None = None
        self._nombres_equipos: list[str] = []
        self._ruta: Path | None = None

    # ------------------------------------------------------------------
    # Carga
    # ------------------------------------------------------------------

    def cargar_csv(self, ruta: str | Path) -> None:
        """Lee un CSV y reemplaza la matriz actual.

        Acepta coma, punto y coma o tabulación como separador, y una primera
        fila opcional con los nombres de los equipos. Si el archivo tiene algún
        problema se lanza :class:`ErrorDatos` y el estado anterior del modelo
        queda intacto.
        """
        ruta = Path(ruta)
        if not ruta.is_file():
            raise ErrorDatos(f"El archivo no existe: {ruta}")

        # utf-8-sig descarta la marca BOM que agregan algunos editores de Windows.
        try:
            texto = ruta.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            # Respaldo para archivos guardados con la codificación antigua de Windows.
            texto = ruta.read_text(encoding="latin-1")
        except OSError as error:
            raise ErrorDatos(f"No se pudo leer el archivo: {error}") from error

        lineas = [linea for linea in texto.splitlines() if linea.strip()]
        if not lineas:
            raise ErrorDatos("El archivo CSV está vacío: no tiene ninguna fila de datos.")

        separador = self._detectar_separador(lineas[0])
        filas_texto = [
            [celda.strip() for celda in fila]
            for fila in csv.reader(lineas, delimiter=separador)
        ]

        # Encabezado: si alguna celda de la primera fila no es un número, se toma
        # la fila completa como los nombres de los equipos.
        hay_encabezado = any(not self._es_numero(celda) for celda in filas_texto[0])
        if hay_encabezado:
            nombres = filas_texto[0]
            filas_datos = filas_texto[1:]
            desplazamiento = 2  # número de línea de la primera fila de datos
        else:
            nombres = []
            filas_datos = filas_texto
            desplazamiento = 1

        if not filas_datos:
            raise ErrorDatos(
                "El archivo CSV solo tiene encabezado: no hay filas de datos."
            )

        ancho = len(filas_datos[0])
        for posicion, fila in enumerate(filas_datos):
            if len(fila) != ancho:
                raise ErrorDatos(
                    f"La tabla no es rectangular: la línea {posicion + desplazamiento} "
                    f"tiene {len(fila)} columnas y se esperaban {ancho}."
                )

        matriz = np.empty((len(filas_datos), ancho), dtype=np.float64)
        for i, fila in enumerate(filas_datos):
            for j, celda in enumerate(fila):
                if not self._es_numero(celda):
                    raise ErrorDatos(
                        f"La celda de la línea {i + desplazamiento}, columna {j + 1} "
                        f"no es un número válido: {celda!r}"
                    )
                matriz[i, j] = float(celda)

        if not np.all(np.isfinite(matriz)):
            raise ErrorDatos(
                "La tabla contiene valores no finitos (NaN o infinito), que no "
                "representan una potencia medible."
            )
        negativos = np.argwhere(matriz < 0)
        if negativos.size:
            i, j = negativos[0]
            raise ErrorDatos(
                f"La potencia de la fila {i}, columna {j} es negativa "
                f"({matriz[i, j]:g} W): una potencia consumida no puede ser menor "
                f"que cero."
            )

        if hay_encabezado and len(nombres) != ancho:
            raise ErrorDatos(
                f"El encabezado tiene {len(nombres)} nombres pero los datos tienen "
                f"{ancho} columnas."
            )

        # Sin encabezado generamos nombres para que la tabla índice <-> nombre
        # siempre tenga algo que mostrar.
        self._matriz = matriz
        self._nombres_equipos = nombres if hay_encabezado else [
            f"Equipo {j}" for j in range(ancho)
        ]
        self._ruta = ruta

    @staticmethod
    def _detectar_separador(primera_linea: str) -> str:
        """Elige el separador que más veces aparece en la primera línea."""
        candidatos = [",", ";", "\t"]
        mejor = max(candidatos, key=primera_linea.count)
        return mejor if primera_linea.count(mejor) > 0 else ","

    @staticmethod
    def _es_numero(texto: str) -> bool:
        """True si la celda completa es un número (``"12abc"`` no lo es)."""
        if not texto:
            return False
        try:
            float(texto)
        except ValueError:
            return False
        return True

    # ------------------------------------------------------------------
    # Consultas
    # ------------------------------------------------------------------

    @property
    def cargado(self) -> bool:
        return self._matriz is not None

    @property
    def matriz(self) -> np.ndarray:
        self._exigir_cargado()
        assert self._matriz is not None
        return self._matriz

    @property
    def nombres_equipos(self) -> list[str]:
        self._exigir_cargado()
        return list(self._nombres_equipos)

    @property
    def ruta(self) -> Path | None:
        return self._ruta

    def dimensiones(self) -> tuple[int, int]:
        """Devuelve (intervalos, equipos) de la matriz original."""
        filas, columnas = self.matriz.shape
        return int(filas), int(columnas)

    def mapa_indice_nombre(self) -> list[tuple[int, str]]:
        """Pares (índice de columna, nombre del equipo) para mostrar en la GUI."""
        return list(enumerate(self.nombres_equipos))

    def potencia_por_intervalo_original(self) -> np.ndarray:
        """Suma de potencias de cada fila de la matriz ORIGINAL, en W.

        Se usa **solo** como criterio de la selección por máscara y para que la
        GUI pueda mostrar al usuario contra qué se compara el umbral. No es el
        resultado que se reporta: ese lo entrega el núcleo C++.
        """
        return self.matriz.sum(axis=1)

    def _exigir_cargado(self) -> None:
        if self._matriz is None:
            raise ErrorDatos("Primero debe cargar un archivo CSV.")

    # ------------------------------------------------------------------
    # Selecciones
    # ------------------------------------------------------------------

    def seleccion_todo(self) -> Seleccion:
        """Toda la matriz, sin recortar nada."""
        filas, columnas = self.dimensiones()
        return self.seleccion_explicita(
            list(range(filas)), list(range(columnas)), descripcion="Toda la tabla"
        )

    def seleccion_explicita(
        self,
        filas: list[int],
        columnas: list[int],
        descripcion: str | None = None,
    ) -> Seleccion:
        """Selección (a): listas explícitas de filas y columnas.

        Usa ``np.ix_``, que construye el producto cartesiano de los dos vectores
        de índices y **conserva el orden pedido**. Eso permite reordenar o
        repetir filas y columnas, algo que el corte con rebanadas no puede hacer.
        """
        self._exigir_cargado()
        total_filas, total_columnas = self.dimensiones()

        filas = self._normalizar_indices(filas, total_filas, "fila")
        columnas = self._normalizar_indices(columnas, total_columnas, "columna")

        submatriz = self.matriz[np.ix_(filas, columnas)]
        texto = descripcion or f"Filas {filas} x columnas {columnas}"
        return Seleccion(
            submatriz=submatriz,
            indices_filas=filas,
            indices_columnas=columnas,
            nombres_equipos=[self._nombres_equipos[j] for j in columnas],
            descripcion=texto,
        )

    def seleccion_corte(
        self,
        fila_inicio: int,
        fila_fin: int,
        fila_paso: int,
        columna_inicio: int,
        columna_fin: int,
        columna_paso: int,
    ) -> Seleccion:
        """Selección (b): corte ``inicio:fin:paso`` en filas y columnas.

        El índice ``fin`` queda **excluido**, igual que en las rebanadas de
        Python, y el paso debe ser estrictamente positivo.
        """
        self._exigir_cargado()
        total_filas, total_columnas = self.dimensiones()

        filas = self._indices_de_corte(
            fila_inicio, fila_fin, fila_paso, total_filas, "filas"
        )
        columnas = self._indices_de_corte(
            columna_inicio, columna_fin, columna_paso, total_columnas, "columnas"
        )

        # Se aplica el corte directamente, que es la operación que pide el
        # enunciado; np.ix_ se reserva para la selección explícita.
        submatriz = self.matriz[
            fila_inicio:fila_fin:fila_paso, columna_inicio:columna_fin:columna_paso
        ]

        descripcion = (
            f"Corte filas [{fila_inicio}:{fila_fin}:{fila_paso}] x "
            f"columnas [{columna_inicio}:{columna_fin}:{columna_paso}]"
        )
        return Seleccion(
            submatriz=submatriz,
            indices_filas=filas,
            indices_columnas=columnas,
            nombres_equipos=[self._nombres_equipos[j] for j in columnas],
            descripcion=descripcion,
        )

    def seleccion_mascara(
        self, umbral_w: float, columnas: list[int]
    ) -> Seleccion:
        """Selección (c): filas cuya potencia total supera un umbral.

        El umbral se compara contra la suma de cada fila de la matriz
        **ORIGINAL** (todas las columnas), no de la submatriz. Es decir: primero
        se decide qué intervalos interesan según la demanda total, y después se
        recortan los equipos que se quieren mirar.
        """
        self._exigir_cargado()
        total_filas, total_columnas = self.dimensiones()

        try:
            umbral = float(umbral_w)
        except (TypeError, ValueError) as error:
            raise ErrorDatos(f"El umbral no es un número: {umbral_w!r}") from error
        if not np.isfinite(umbral):
            raise ErrorDatos("El umbral debe ser un número finito.")

        columnas = self._normalizar_indices(columnas, total_columnas, "columna")

        potencia_original = self.potencia_por_intervalo_original()
        mascara = potencia_original >= umbral
        filas = [int(i) for i in np.flatnonzero(mascara)]

        if not filas:
            maximo = float(potencia_original.max())
            raise ErrorDatos(
                f"Ninguna fila alcanza el umbral de {umbral:g} W. "
                f"La potencia total más alta de la tabla es {maximo:g} W."
            )

        submatriz = self.matriz[np.ix_(filas, columnas)]
        descripcion = (
            f"Máscara: potencia total de la fila >= {umbral:g} W "
            f"(filas {filas}) x columnas {columnas}"
        )
        return Seleccion(
            submatriz=submatriz,
            indices_filas=filas,
            indices_columnas=columnas,
            nombres_equipos=[self._nombres_equipos[j] for j in columnas],
            descripcion=descripcion,
        )

    # ------------------------------------------------------------------
    # Validación de índices
    # ------------------------------------------------------------------

    @staticmethod
    def _normalizar_indices(indices, limite: int, etiqueta: str) -> list[int]:
        """Convierte a lista de enteros y comprueba que estén dentro del rango."""
        if indices is None:
            raise ErrorDatos(f"No se indicó ninguna {etiqueta}.")

        lista = list(indices)
        if not lista:
            raise ErrorDatos(
                f"La selección de {etiqueta}s está vacía: debe elegir al menos una."
            )

        normalizados: list[int] = []
        for valor in lista:
            try:
                entero = int(valor)
            except (TypeError, ValueError) as error:
                raise ErrorDatos(
                    f"El índice de {etiqueta} {valor!r} no es un número entero."
                ) from error
            if entero < 0 or entero >= limite:
                raise ErrorDatos(
                    f"El índice de {etiqueta} {entero} está fuera de rango: "
                    f"debe estar entre 0 y {limite - 1}."
                )
            normalizados.append(entero)
        return normalizados

    @staticmethod
    def _indices_de_corte(
        inicio: int, fin: int, paso: int, limite: int, etiqueta: str
    ) -> list[int]:
        """Valida un corte y devuelve los índices que produce."""
        try:
            inicio, fin, paso = int(inicio), int(fin), int(paso)
        except (TypeError, ValueError) as error:
            raise ErrorDatos(
                f"El corte de {etiqueta} debe usar números enteros."
            ) from error

        if paso <= 0:
            raise ErrorDatos(
                f"El paso del corte de {etiqueta} debe ser mayor que cero y se "
                f"recibió {paso}."
            )
        if inicio < 0:
            raise ErrorDatos(
                f"El inicio del corte de {etiqueta} no puede ser negativo "
                f"(se recibió {inicio})."
            )
        if fin > limite:
            raise ErrorDatos(
                f"El fin del corte de {etiqueta} es {fin} pero la tabla solo tiene "
                f"{limite} {etiqueta} (recuerde que el fin queda excluido)."
            )
        if inicio >= fin:
            raise ErrorDatos(
                f"El corte de {etiqueta} está vacío: el inicio ({inicio}) debe ser "
                f"menor que el fin ({fin}), que queda excluido."
            )

        return list(range(inicio, fin, paso))
