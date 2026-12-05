// serializacion.hpp - Construccion del JSON de salida del nucleo.
#ifndef SERIALIZACION_HPP
#define SERIALIZACION_HPP

#include <string>

#include "errores.hpp"
#include "modelo.hpp"

// JSON de exito. Incluye los datos de entrada relevantes (dimensiones, delta_t,
// tarifa, nombres e indices) junto con los resultados, para que el archivo sea
// autoexplicativo y se pueda auditar sin tener el CSV original a la mano.
std::string serializar_resultado(const EntradaCalculo& entrada,
                                 const ResultadoCalculo& resultado);

// JSON de error. Siempre lleva "ok": false, el codigo numerico y el mensaje.
std::string serializar_error(CodigoSalida codigo, const std::string& mensaje);

#endif  // SERIALIZACION_HPP
