// lector_csv.hpp - Lectura de la matriz de potencias desde un archivo CSV.
#ifndef LECTOR_CSV_HPP
#define LECTOR_CSV_HPP

#include <string>

#include "modelo.hpp"

// Lee un CSV y devuelve la matriz de potencias.
//
// Formato aceptado:
//   - Separador: coma, punto y coma o tabulacion (se detecta en la primera linea).
//   - Primera fila opcional con los nombres de los equipos. Se considera
//     encabezado si alguna de sus celdas NO es un numero.
//   - Saltos de linea de Windows o de Unix; las lineas en blanco se ignoran.
//
// El CSV no transporta delta_t ni la tarifa: esos valores deben llegar por las
// banderas --dt y --tarifa, de modo que las banderas de presencia del resultado
// quedan en falso.
//
// Lanza ErrorNucleo(ENTRADA) indicando fila y columna si una celda no es numerica.
EntradaCalculo leer_csv(const std::string& ruta);

#endif  // LECTOR_CSV_HPP
