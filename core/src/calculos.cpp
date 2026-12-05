#include "calculos.hpp"

#include <cstddef>
#include <vector>

ResultadoCalculo calcular(const EntradaCalculo& entrada) {
    const std::size_t m = entrada.filas();     // intervalos
    const std::size_t n = entrada.columnas();  // equipos

    ResultadoCalculo resultado;
    resultado.energia_por_equipo_kwh.assign(n, 0.0);
    resultado.potencia_total_por_intervalo_w.assign(m, 0.0);

    // Acumuladores en vatios. Trabajar primero en W (y no en kWh) evita dividir
    // entre 1000 dentro del bucle, que es donde se acumularia el error de redondeo.
    std::vector<double> suma_potencia_por_equipo_w(n, 0.0);

    // Un solo recorrido de la matriz: por cada celda alimentamos a la vez la suma
    // de su columna (equipo) y la suma de su fila (intervalo).
    for (std::size_t i = 0; i < m; ++i) {
        double suma_fila_w = 0.0;
        for (std::size_t j = 0; j < n; ++j) {
            const double potencia = entrada.potencias_w[i][j];
            suma_fila_w += potencia;
            suma_potencia_por_equipo_w[j] += potencia;
        }
        // P_i: potencia total demandada durante el intervalo i.
        resultado.potencia_total_por_intervalo_w[i] = suma_fila_w;
    }

    // E_j = (suma de potencias del equipo j) * delta_t / 1000.
    // La suma total se acumula en W*h y se divide una sola vez: es algebraicamente
    // identico a sumar los E_j, pero con menos operaciones en punto flotante.
    double energia_total_wh = 0.0;
    for (std::size_t j = 0; j < n; ++j) {
        const double energia_equipo_wh = suma_potencia_por_equipo_w[j] * entrada.delta_t_horas;
        resultado.energia_por_equipo_kwh[j] = energia_equipo_wh / 1000.0;
        energia_total_wh += energia_equipo_wh;
    }

    resultado.energia_total_kwh = energia_total_wh / 1000.0;
    resultado.costo_total_cop = entrada.tarifa_cop_kwh * resultado.energia_total_kwh;

    return resultado;
}
