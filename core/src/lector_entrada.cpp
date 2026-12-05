#include "lector_entrada.hpp"

#include <algorithm>
#include <cctype>
#include <string>
#include <vector>

#include "archivo.hpp"
#include "errores.hpp"
#include "json_minimo.hpp"
#include "lector_csv.hpp"

namespace {

// Devuelve la extension en minusculas, incluyendo el punto. Cadena vacia si no hay.
std::string extension_en_minusculas(const std::string& ruta) {
    const std::size_t punto = ruta.find_last_of('.');
    if (punto == std::string::npos) return std::string();

    // Un punto que aparezca antes de la ultima barra no es una extension
    // (por ejemplo "../datos/archivo").
    const std::size_t barra = ruta.find_last_of("/\\");
    if (barra != std::string::npos && punto < barra) return std::string();

    std::string extension = ruta.substr(punto);
    std::transform(extension.begin(), extension.end(), extension.begin(),
                   [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
    return extension;
}

// Lee un arreglo JSON de numeros enteros usado como lista de indices.
std::vector<long long> leer_indices(const ValorJson& valor, const std::string& campo) {
    std::vector<long long> indices;
    for (const ValorJson& elemento : valor.elementos(campo)) {
        indices.push_back(static_cast<long long>(elemento.numero_valor(campo)));
    }
    return indices;
}

}  // namespace

EntradaCalculo leer_json(const std::string& ruta) {
    const std::string contenido = leer_archivo_texto(ruta);
    const ValorJson raiz = analizar_json(contenido);

    if (!raiz.es_objeto()) {
        throw ErrorNucleo(CodigoSalida::ENTRADA,
                          "El JSON de entrada debe ser un objeto con el campo potencias_w");
    }

    EntradaCalculo entrada;

    // --- Campo obligatorio: la matriz de potencias ---
    const ValorJson* potencias = raiz.buscar("potencias_w");
    if (potencias == nullptr) {
        throw ErrorNucleo(CodigoSalida::ENTRADA,
                          "El JSON de entrada no tiene el campo obligatorio potencias_w");
    }
    for (const ValorJson& fila_json : potencias->elementos("potencias_w")) {
        std::vector<double> fila;
        for (const ValorJson& celda : fila_json.elementos("potencias_w")) {
            fila.push_back(celda.numero_valor("potencias_w"));
        }
        entrada.potencias_w.push_back(std::move(fila));
    }

    // --- Campos opcionales en el archivo, obligatorios para calcular ---
    // Se registran con una bandera de presencia para poder distinguir "no vino"
    // de "vino con valor cero", que es invalido y debe reportarse como tal.
    if (const ValorJson* dt = raiz.buscar("delta_t_horas")) {
        entrada.delta_t_horas = dt->numero_valor("delta_t_horas");
        entrada.trae_delta_t = true;
    }
    if (const ValorJson* tarifa = raiz.buscar("tarifa_cop_kwh")) {
        entrada.tarifa_cop_kwh = tarifa->numero_valor("tarifa_cop_kwh");
        entrada.trae_tarifa = true;
    }

    // --- Metadatos de trazabilidad: se copian a la salida, no se usan al calcular ---
    if (const ValorJson* equipos = raiz.buscar("equipos")) {
        for (const ValorJson& nombre : equipos->elementos("equipos")) {
            entrada.equipos.push_back(nombre.cadena_valor("equipos"));
        }
    }
    if (const ValorJson* filas = raiz.buscar("indices_filas")) {
        entrada.indices_filas = leer_indices(*filas, "indices_filas");
    }
    if (const ValorJson* columnas = raiz.buscar("indices_columnas")) {
        entrada.indices_columnas = leer_indices(*columnas, "indices_columnas");
    }

    return entrada;
}

EntradaCalculo leer_entrada(const std::string& ruta) {
    const std::string extension = extension_en_minusculas(ruta);

    if (extension == ".json") return leer_json(ruta);
    if (extension == ".csv") return leer_csv(ruta);

    throw ErrorNucleo(CodigoSalida::USO,
                      "Extension de archivo no reconocida (" +
                          (extension.empty() ? std::string("sin extension") : extension) +
                          "): use un archivo .json o .csv");
}
