// calculos.hpp - El calculo de energia y costo. Es el corazon del examen.
#ifndef CALCULOS_HPP
#define CALCULOS_HPP

#include "modelo.hpp"

// Calcula, sobre la submatriz ya seleccionada:
//
//   E_j = suma_i ( P_ij * delta_t ) / 1000     energia por equipo        [kWh]
//   E   = suma_j E_j                           energia total            [kWh]
//   C   = tarifa * E                           costo total              [COP]
//   P_i = suma_j P_ij                          potencia por intervalo   [W]
//
// Requiere que validar_entrada() haya pasado antes: aqui ya no se revisan los
// datos, solo se calcula.
ResultadoCalculo calcular(const EntradaCalculo& entrada);

#endif  // CALCULOS_HPP
