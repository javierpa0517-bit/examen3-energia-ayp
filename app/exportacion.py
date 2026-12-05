"""Exportación de resultados a archivos JSON y CSV.

Lo que se guarda son los datos que devolvió el núcleo C++ más la selección que
los produjo, de modo que el archivo exportado se pueda auditar por sí solo: se
sabe qué filas y columnas se usaron, con qué Δt y con qué tarifa.
"""

from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path

from modelo_datos import Seleccion


def exportar_json(
    ruta: str | Path,
    seleccion: Seleccion,
    resultado: dict,
    archivo_origen: str | Path | None = None,
) -> Path:
    """Guarda la selección y el resultado completo del núcleo en un JSON."""
    ruta = Path(ruta)
    contenido = {
        "generado": datetime.now().isoformat(timespec="seconds"),
        "archivo_origen": str(archivo_origen) if archivo_origen else None,
        "criterio_seleccion": seleccion.descripcion,
        "submatriz_w": seleccion.submatriz.tolist(),
        "resultado_nucleo": resultado,
    }
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(
        json.dumps(contenido, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return ruta


def exportar_csv(ruta: str | Path, seleccion: Seleccion, resultado: dict) -> Path:
    """Guarda la submatriz y los resultados en un CSV legible en Excel.

    Se usa punto y coma como separador y coma como separador decimal, que es lo
    que espera Excel en configuración regional de Colombia.
    """
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)

    energias = resultado.get("energia_por_equipo_kwh", [])
    potencias = resultado.get("potencia_total_por_intervalo_w", [])

    def decimal(valor) -> str:
        return f"{float(valor):g}".replace(".", ",")

    with ruta.open("w", encoding="utf-8-sig", newline="") as flujo:
        escritor = csv.writer(flujo, delimiter=";")

        escritor.writerow(["Criterio de seleccion", seleccion.descripcion])
        escritor.writerow(["Delta t (h)", decimal(resultado.get("delta_t_horas", 0))])
        escritor.writerow(
            ["Tarifa (COP/kWh)", decimal(resultado.get("tarifa_cop_kwh", 0))]
        )
        escritor.writerow([])

        # Submatriz: una fila por intervalo, con su índice original y su P_i.
        escritor.writerow(
            ["Intervalo"] + list(seleccion.nombres_equipos) + ["P_i total (W)"]
        )
        for posicion, indice_fila in enumerate(seleccion.indices_filas):
            fila = [str(indice_fila)]
            fila += [decimal(v) for v in seleccion.submatriz[posicion]]
            if posicion < len(potencias):
                fila.append(decimal(potencias[posicion]))
            escritor.writerow(fila)

        escritor.writerow([])
        escritor.writerow(["Equipo", "Energia (kWh)"])
        for nombre, energia in zip(seleccion.nombres_equipos, energias):
            escritor.writerow([nombre, decimal(energia)])

        escritor.writerow([])
        escritor.writerow(
            ["Energia total (kWh)", decimal(resultado.get("energia_total_kwh", 0))]
        )
        escritor.writerow(
            ["Costo total (COP)", decimal(resultado.get("costo_total_cop", 0))]
        )

    return ruta


def nombre_sugerido(prefijo: str = "resultado", extension: str = "json") -> str:
    """Nombre con fecha y hora, para no sobrescribir exportaciones anteriores."""
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{prefijo}_{marca}.{extension}"
