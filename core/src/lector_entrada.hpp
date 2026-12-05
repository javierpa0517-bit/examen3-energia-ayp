// lector_entrada.hpp - Punto unico de entrada de datos: despacha por extension.
#ifndef LECTOR_ENTRADA_HPP
#define LECTOR_ENTRADA_HPP

#include <string>

#include "modelo.hpp"

// Lee el archivo de entrada eligiendo el lector segun su extension:
//   .json -> leer_json()  (lleva la matriz, delta_t, la tarifa y los metadatos)
//   .csv  -> leer_csv()   (lleva solo la matriz; delta_t y tarifa van por bandera)
//
// La comparacion de la extension no distingue mayusculas de minusculas.
// Lanza ErrorNucleo(USO) si la extension no es ninguna de las dos.
EntradaCalculo leer_entrada(const std::string& ruta);

// Lee la entrada en formato JSON. Expuesta por separado para poder probarla sola.
EntradaCalculo leer_json(const std::string& ruta);

#endif  // LECTOR_ENTRADA_HPP
