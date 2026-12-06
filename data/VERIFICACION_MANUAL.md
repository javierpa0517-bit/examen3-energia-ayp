# Verificación manual de los cálculos

Archivo: data/consumo_hogar.csv · Δt = 1 h · tarifa = 800 COP/kWh

## Cálculo a mano

Nevera: 120 W en 12 intervalos
  E = 120 × 12 × 1 / 1000 = 1,44 kWh

Lavadora: 450 W en 2 intervalos
  E = 450 × 2 × 1 / 1000 = 0,90 kWh

Televisor: 90 W en 4 intervalos + 140 W en 3 intervalos (780 W en total)
  E = 780 × 1 / 1000 = 0,78 kWh

Aire: 1100 W en 4 intervalos
  E = 1100 × 4 × 1 / 1000 = 4,40 kWh

Computador: 65 W en 6 intervalos
  E = 65 × 6 × 1 / 1000 = 0,39 kWh

Energía total:
  E_total = 1,44 + 0,90 + 0,78 + 4,40 + 0,39 = 7,91 kWh

Costo total:
  Costo = 7,91 × 800 = 6 328 COP

## Comparación

| Magnitud | Calculado a mano | Devuelto por el programa | ¿Coincide? |
|---|---|---|---|
| Energía nevera | 1,44 kWh | 1,44 kWh | Sí |
| Energía lavadora | 0,90 kWh | 0,90 kWh | Sí |
| Energía aire | 4,40 kWh | 4,40 kWh | Sí |
| Energía total | 7,91 kWh | 7,91 kWh | Sí |
| Costo total | 6 328 COP | 6 328 COP | Sí |

## Archivos inválidos

| Archivo | Mensaje del núcleo | Código |
|---|---|---|
| solo_encabezado.csv | El archivo CSV solo tiene encabezado: no hay filas de datos | 3 |
| celda_vacia.csv | La celda de la linea 2, columna 2 del CSV no es un numero valido: | 2 |
