// validacion.hpp - Reglas de dominio que debe cumplir la entrada antes de calcular.
#ifndef VALIDACION_HPP
#define VALIDACION_HPP

#include "modelo.hpp"

// Comprueba, en este orden y deteniendose en el primer incumplimiento:
//   1. La tabla no esta vacia (al menos una fila y una columna).
//   2. La tabla es rectangular (todas las filas tienen la misma cantidad de columnas).
//   3. Toda potencia es un numero finito y mayor o igual a cero.
//   4. delta_t es finito y estrictamente mayor que cero.
//   5. La tarifa es finita y mayor o igual a cero.
//   6. Los metadatos opcionales, si vienen, tienen el tamano correcto.
//
// Lanza ErrorNucleo(VALIDACION) con un mensaje que nombra la fila y la columna
// exactas del problema. No modifica la entrada.
void validar_entrada(const EntradaCalculo& entrada);

#endif  // VALIDACION_HPP
