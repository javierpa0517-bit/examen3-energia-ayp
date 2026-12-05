// modelo.hpp - Estructuras de datos que viajan entre las capas del nucleo.
#ifndef MODELO_HPP
#define MODELO_HPP

#include <cstddef>
#include <string>
#include <vector>

// Datos tal como se leyeron del archivo de entrada, ANTES de validarlos.
// La matriz esta en vatios; las filas son intervalos de igual duracion y las
// columnas son equipos.
struct EntradaCalculo {
    std::vector<std::vector<double>> potencias_w;  // matriz m x n [W]
    double delta_t_horas  = 0.0;                   // duracion de cada intervalo [h]
    double tarifa_cop_kwh = 0.0;                   // precio de la energia [COP/kWh]

    // Metadatos opcionales: solo sirven para trazabilidad. El nucleo los copia
    // al JSON de salida pero NO los usa para calcular.
    std::vector<std::string>  equipos;           // nombres de las columnas
    std::vector<long long>    indices_filas;     // indices originales de las filas
    std::vector<long long>    indices_columnas;  // indices originales de las columnas

    // Banderas de presencia: permiten distinguir "no venia en el archivo" de
    // "venia con valor 0", que es un dato invalido y debe reportarse como tal.
    bool trae_delta_t = false;
    bool trae_tarifa  = false;

    std::size_t filas() const { return potencias_w.size(); }
    std::size_t columnas() const {
        return potencias_w.empty() ? 0u : potencias_w.front().size();
    }
};

// Resultado del calculo. Es exactamente lo que se serializa al JSON de salida.
struct ResultadoCalculo {
    std::vector<double> energia_por_equipo_kwh;          // longitud n (columnas)
    std::vector<double> potencia_total_por_intervalo_w;  // longitud m (filas)
    double energia_total_kwh = 0.0;
    double costo_total_cop   = 0.0;
};

#endif  // MODELO_HPP
