#include "archivo.hpp"

#include <fstream>
#include <sstream>

#include "errores.hpp"

std::string leer_archivo_texto(const std::string& ruta) {
    // Modo binario: no queremos que Windows traduzca saltos de linea a nuestras
    // espaldas. El manejo de \r lo hacemos nosotros, de forma explicita.
    std::ifstream flujo(ruta, std::ios::binary);
    if (!flujo) {
        throw ErrorNucleo(CodigoSalida::ENTRADA,
                          "No se pudo abrir el archivo de entrada: " + ruta);
    }

    std::ostringstream memoria;
    memoria << flujo.rdbuf();
    std::string contenido = memoria.str();

    if (flujo.bad()) {
        throw ErrorNucleo(CodigoSalida::ENTRADA,
                          "Error de lectura en el archivo: " + ruta);
    }

    // BOM de UTF-8 = EF BB BF
    if (contenido.size() >= 3 &&
        static_cast<unsigned char>(contenido[0]) == 0xEF &&
        static_cast<unsigned char>(contenido[1]) == 0xBB &&
        static_cast<unsigned char>(contenido[2]) == 0xBF) {
        contenido.erase(0, 3);
    }

    return contenido;
}

void escribir_archivo_texto(const std::string& ruta, const std::string& contenido) {
    std::ofstream flujo(ruta, std::ios::binary);
    if (!flujo) {
        throw ErrorNucleo(CodigoSalida::SALIDA,
                          "No se pudo crear el archivo de salida: " + ruta);
    }
    flujo << contenido;
    flujo.flush();
    if (!flujo) {
        throw ErrorNucleo(CodigoSalida::SALIDA,
                          "Error de escritura en el archivo de salida: " + ruta);
    }
}
