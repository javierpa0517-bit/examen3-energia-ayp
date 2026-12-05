#include "serializacion.hpp"

#include <string>
#include <vector>

#include "json_minimo.hpp"

namespace {

const char* const SANGRIA = "  ";

// Serializa un vector de double como arreglo JSON en una sola linea.
std::string arreglo_numeros(const std::vector<double>& valores) {
    std::string salida = "[";
    for (std::size_t k = 0; k < valores.size(); ++k) {
        if (k > 0) salida += ", ";
        salida += formatear_numero_json(valores[k]);
    }
    salida += "]";
    return salida;
}

std::string arreglo_enteros(const std::vector<long long>& valores) {
    std::string salida = "[";
    for (std::size_t k = 0; k < valores.size(); ++k) {
        if (k > 0) salida += ", ";
        salida += std::to_string(valores[k]);
    }
    salida += "]";
    return salida;
}

std::string arreglo_cadenas(const std::vector<std::string>& valores) {
    std::string salida = "[";
    for (std::size_t k = 0; k < valores.size(); ++k) {
        if (k > 0) salida += ", ";
        salida += "\"" + escapar_cadena_json(valores[k]) + "\"";
    }
    salida += "]";
    return salida;
}

// Agrega una linea "clave": valor con la coma correspondiente.
void agregar_campo(std::string& destino, const std::string& clave,
                   const std::string& valor_json, bool es_ultimo) {
    destino += SANGRIA;
    destino += "\"" + clave + "\": " + valor_json;
    destino += es_ultimo ? "\n" : ",\n";
}

}  // namespace

std::string serializar_resultado(const EntradaCalculo& entrada,
                                 const ResultadoCalculo& resultado) {
    std::string salida = "{\n";

    agregar_campo(salida, "ok", "true", false);
    agregar_campo(salida, "filas", std::to_string(entrada.filas()), false);
    agregar_campo(salida, "columnas", std::to_string(entrada.columnas()), false);
    agregar_campo(salida, "delta_t_horas",
                  formatear_numero_json(entrada.delta_t_horas), false);
    agregar_campo(salida, "tarifa_cop_kwh",
                  formatear_numero_json(entrada.tarifa_cop_kwh), false);
    agregar_campo(salida, "equipos", arreglo_cadenas(entrada.equipos), false);
    agregar_campo(salida, "indices_filas", arreglo_enteros(entrada.indices_filas), false);
    agregar_campo(salida, "indices_columnas",
                  arreglo_enteros(entrada.indices_columnas), false);
    agregar_campo(salida, "energia_por_equipo_kwh",
                  arreglo_numeros(resultado.energia_por_equipo_kwh), false);
    agregar_campo(salida, "energia_total_kwh",
                  formatear_numero_json(resultado.energia_total_kwh), false);
    agregar_campo(salida, "costo_total_cop",
                  formatear_numero_json(resultado.costo_total_cop), false);
    agregar_campo(salida, "potencia_total_por_intervalo_w",
                  arreglo_numeros(resultado.potencia_total_por_intervalo_w), true);

    salida += "}\n";
    return salida;
}

std::string serializar_error(CodigoSalida codigo, const std::string& mensaje) {
    std::string salida = "{\n";
    agregar_campo(salida, "ok", "false", false);
    agregar_campo(salida, "codigo", std::to_string(static_cast<int>(codigo)), false);
    agregar_campo(salida, "error", "\"" + escapar_cadena_json(mensaje) + "\"", true);
    salida += "}\n";
    return salida;
}
