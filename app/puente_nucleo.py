"""Puente entre la interfaz de Python y el ejecutable de cálculo en C++.

Esta es la única clase que conoce el contrato de intercambio: cómo se arma el
JSON de entrada, cómo se invoca el proceso y cómo se interpretan su salida y su
código de retorno. Si el contrato cambia, solo este archivo se toca.

Los resultados se devuelven **tal como los produjo el C++**, sin recalcular ni
redondear nada en Python.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from modelo_datos import Seleccion

# Significado de los códigos de salida del núcleo (ver core/src/errores.hpp).
DESCRIPCION_CODIGOS = {
    0: "éxito",
    1: "uso incorrecto del programa",
    2: "no se pudo leer o interpretar la entrada",
    3: "los datos no cumplen una regla de validación",
    4: "no se pudo escribir la salida",
}


class ErrorNucleo(Exception):
    """El núcleo C++ terminó con un código distinto de cero.

    Atributos:
        codigo: código de salida del proceso (ver ``DESCRIPCION_CODIGOS``).
        salida_cruda: lo que imprimió el proceso, útil para depurar.
    """

    def __init__(self, mensaje: str, codigo: int | None = None, salida_cruda: str = ""):
        super().__init__(mensaje)
        self.codigo = codigo
        self.salida_cruda = salida_cruda

    def __str__(self) -> str:
        base = super().__str__()
        if self.codigo is None:
            return base
        detalle = DESCRIPCION_CODIGOS.get(self.codigo, "código desconocido")
        return f"{base}\n(código de salida {self.codigo}: {detalle})"


class PuenteNucleo:
    """Invoca el ejecutable del núcleo y traduce su respuesta a objetos Python."""

    #: Tiempo máximo que se espera al proceso antes de darlo por colgado.
    TIEMPO_LIMITE_SEGUNDOS = 30

    def __init__(self, ruta_ejecutable: str | Path | None = None) -> None:
        self._ruta = (
            Path(ruta_ejecutable) if ruta_ejecutable else self._localizar_ejecutable()
        )

    # ------------------------------------------------------------------
    # Localización del ejecutable
    # ------------------------------------------------------------------

    @staticmethod
    def _raiz_proyecto() -> Path:
        """Carpeta raíz del proyecto, deducida de la ubicación de este archivo.

        Se calcula a partir de ``__file__`` y no del directorio de trabajo, para
        que la app funcione sin importar desde dónde se la ejecute.
        """
        return Path(__file__).resolve().parent.parent

    @classmethod
    def _localizar_ejecutable(cls) -> Path:
        carpeta = cls._raiz_proyecto() / "core" / "bin"
        candidatos = [carpeta / "nucleo_energia.exe", carpeta / "nucleo_energia"]
        for candidato in candidatos:
            if candidato.is_file():
                return candidato
        # Se devuelve el nombre esperado aunque no exista: así el mensaje de error
        # de verificar_disponible() puede mostrar la ruta concreta que falta.
        return candidatos[0] if os.name == "nt" else candidatos[1]

    @property
    def ruta(self) -> Path:
        return self._ruta

    @property
    def disponible(self) -> bool:
        return self._ruta.is_file()

    def verificar_disponible(self) -> None:
        """Lanza :class:`ErrorNucleo` con instrucciones si el .exe no está."""
        if self.disponible:
            return
        raise ErrorNucleo(
            "No se encontró el ejecutable del núcleo de cálculo en:\n"
            f"  {self._ruta}\n\n"
            "Compílelo antes de usar la aplicación:\n"
            "  cd core\n"
            "  mingw32-make\n"
            "o, si no tiene make, ejecute core\\compilar.bat"
        )

    # ------------------------------------------------------------------
    # Ejecución
    # ------------------------------------------------------------------

    def construir_entrada(
        self, seleccion: Seleccion, delta_t_horas: float, tarifa_cop_kwh: float
    ) -> dict:
        """Arma el diccionario que se serializa como JSON de entrada del núcleo.

        Los índices y los nombres viajan solo para trazabilidad: el núcleo los
        copia a su salida para que el resultado sea auditable por sí solo.
        """
        return {
            "delta_t_horas": float(delta_t_horas),
            "tarifa_cop_kwh": float(tarifa_cop_kwh),
            "equipos": list(seleccion.nombres_equipos),
            "indices_filas": [int(i) for i in seleccion.indices_filas],
            "indices_columnas": [int(j) for j in seleccion.indices_columnas],
            "potencias_w": seleccion.submatriz.tolist(),
        }

    def ejecutar(
        self, seleccion: Seleccion, delta_t_horas: float, tarifa_cop_kwh: float
    ) -> dict:
        """Ejecuta el núcleo sobre una selección y devuelve su JSON de resultado.

        Pasos: escribir un JSON temporal -> lanzar el proceso -> leer su salida
        estándar -> interpretarla. Si el código de retorno no es cero se lanza
        :class:`ErrorNucleo` con el mensaje que explicó el propio núcleo.
        """
        self.verificar_disponible()
        entrada = self.construir_entrada(seleccion, delta_t_horas, tarifa_cop_kwh)

        # delete=False porque en Windows un archivo abierto por Python no puede
        # ser leído por otro proceso; se cierra primero y se borra en el finally.
        descriptor = tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        )
        try:
            json.dump(entrada, descriptor, ensure_ascii=False)
            descriptor.close()

            completado = self._lanzar_proceso([str(self._ruta), descriptor.name])
        finally:
            try:
                os.unlink(descriptor.name)
            except OSError:
                pass  # el archivo temporal es desechable: si no se borra, no importa

        return self._interpretar_salida(completado)

    def _lanzar_proceso(self, comando: list[str]) -> subprocess.CompletedProcess:
        # En Windows se evita que aparezca y desaparezca una ventana de consola
        # cada vez que se ejecuta el cálculo desde la interfaz gráfica.
        banderas = 0
        if sys.platform == "win32":
            banderas = getattr(subprocess, "CREATE_NO_WINDOW", 0)

        try:
            return subprocess.run(
                comando,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=self.TIEMPO_LIMITE_SEGUNDOS,
                creationflags=banderas,
            )
        except subprocess.TimeoutExpired as error:
            raise ErrorNucleo(
                f"El núcleo de cálculo no respondió en "
                f"{self.TIEMPO_LIMITE_SEGUNDOS} segundos y se canceló."
            ) from error
        except OSError as error:
            raise ErrorNucleo(
                f"No se pudo ejecutar el núcleo de cálculo: {error}"
            ) from error

    @staticmethod
    def _interpretar_salida(completado: subprocess.CompletedProcess) -> dict:
        salida = (completado.stdout or "").strip()
        error_estandar = (completado.stderr or "").strip()

        # El núcleo imprime un JSON tanto si acierta como si falla; se intenta
        # leer siempre, porque es la fuente del mensaje más preciso.
        datos: dict | None = None
        if salida:
            try:
                datos = json.loads(salida)
            except json.JSONDecodeError:
                datos = None

        if completado.returncode != 0:
            if isinstance(datos, dict) and datos.get("error"):
                mensaje = str(datos["error"])
            elif error_estandar:
                mensaje = error_estandar
            else:
                mensaje = "El núcleo de cálculo falló sin dar un mensaje."
            raise ErrorNucleo(
                mensaje, codigo=completado.returncode, salida_cruda=salida
            )

        if not isinstance(datos, dict):
            raise ErrorNucleo(
                "El núcleo terminó bien pero su salida no es un JSON válido.",
                codigo=completado.returncode,
                salida_cruda=salida,
            )
        if not datos.get("ok", False):
            raise ErrorNucleo(
                str(datos.get("error", "El núcleo reportó un fallo sin mensaje.")),
                codigo=completado.returncode,
                salida_cruda=salida,
            )

        faltantes = [
            campo
            for campo in (
                "energia_por_equipo_kwh",
                "energia_total_kwh",
                "costo_total_cop",
                "potencia_total_por_intervalo_w",
            )
            if campo not in datos
        ]
        if faltantes:
            raise ErrorNucleo(
                "La respuesta del núcleo está incompleta; faltan los campos: "
                + ", ".join(faltantes),
                codigo=completado.returncode,
                salida_cruda=salida,
            )

        return datos
