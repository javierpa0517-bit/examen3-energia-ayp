#include "validacion.hpp"

#include <cmath>
#include <cstdio>
#include <string>

#include "errores.hpp"

namespace {

[[noreturn]] void fallar(const std::string& mensaje) {
    throw ErrorNucleo(CodigoSalida::VALIDACION, mensaje);
}

// Describe un double para un mensaje de error. Se usa %g y no std::to_string
// porque este ultimo siempre imprime seis decimales ("0.000000 horas" en vez de
// "0 horas"), que confunde mas de lo que informa.
std::string describir(double valor) {
    if (std::isnan(valor)) return "NaN (no es un numero)";
    if (std::isinf(valor)) return valor > 0 ? "infinito" : "menos infinito";

    char tope[64];
    std::snprintf(tope, sizeof(tope), "%.15g", valor);
    return std::string(tope);
}

}  // namespace

void validar_entrada(const EntradaCalculo& entrada) {
    // 1. Tabla no vacia.
    if (entrada.filas() == 0) {
        fallar("La tabla de potencias esta vacia: no tiene ninguna fila");
    }
    if (entrada.columnas() == 0) {
        fallar("La tabla de potencias esta vacia: la primera fila no tiene columnas");
    }

    const std::size_t columnas_esperadas = entrada.columnas();

    // 2. Tabla rectangular.
    for (std::size_t i = 0; i < entrada.filas(); ++i) {
        const std::size_t ancho = entrada.potencias_w[i].size();
        if (ancho != columnas_esperadas) {
            fallar("La matriz no es rectangular: la fila " + std::to_string(i) +
                   " tiene " + std::to_string(ancho) + " columnas y se esperaban " +
                   std::to_string(columnas_esperadas));
        }
    }

    // 3. Potencias finitas y no negativas.
    for (std::size_t i = 0; i < entrada.filas(); ++i) {
        for (std::size_t j = 0; j < columnas_esperadas; ++j) {
            const double potencia = entrada.potencias_w[i][j];
            if (!std::isfinite(potencia)) {
                fallar("La potencia de la fila " + std::to_string(i) + ", columna " +
                       std::to_string(j) + " no es un numero finito: " +
                       describir(potencia));
            }
            if (potencia < 0.0) {
                fallar("La potencia de la fila " + std::to_string(i) + ", columna " +
                       std::to_string(j) + " es negativa (" + describir(potencia) +
                       "): una potencia consumida no puede ser menor que cero");
            }
        }
    }

    // 4. Duracion del intervalo.
    if (!std::isfinite(entrada.delta_t_horas)) {
        fallar("La duracion del intervalo (delta_t) no es un numero finito: " +
               describir(entrada.delta_t_horas));
    }
    if (entrada.delta_t_horas <= 0.0) {
        fallar("La duracion del intervalo (delta_t) debe ser mayor que cero y se "
               "recibio " + describir(entrada.delta_t_horas) + " horas");
    }

    // 5. Tarifa.
    if (!std::isfinite(entrada.tarifa_cop_kwh)) {
        fallar("La tarifa no es un numero finito: " + describir(entrada.tarifa_cop_kwh));
    }
    if (entrada.tarifa_cop_kwh < 0.0) {
        fallar("La tarifa no puede ser negativa y se recibio " +
               describir(entrada.tarifa_cop_kwh) + " COP/kWh");
    }

    // 6. Coherencia de los metadatos opcionales.
    if (!entrada.equipos.empty() && entrada.equipos.size() != columnas_esperadas) {
        fallar("Se recibieron " + std::to_string(entrada.equipos.size()) +
               " nombres de equipo pero la matriz tiene " +
               std::to_string(columnas_esperadas) + " columnas");
    }
    if (!entrada.indices_filas.empty() && entrada.indices_filas.size() != entrada.filas()) {
        fallar("Se recibieron " + std::to_string(entrada.indices_filas.size()) +
               " indices de fila pero la matriz tiene " +
               std::to_string(entrada.filas()) + " filas");
    }
    if (!entrada.indices_columnas.empty() &&
        entrada.indices_columnas.size() != columnas_esperadas) {
        fallar("Se recibieron " + std::to_string(entrada.indices_columnas.size()) +
               " indices de columna pero la matriz tiene " +
               std::to_string(columnas_esperadas) + " columnas");
    }
}
