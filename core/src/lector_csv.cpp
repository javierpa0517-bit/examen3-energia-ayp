#include "lector_csv.hpp"

#include <cstdlib>
#include <string>
#include <vector>

#include "archivo.hpp"
#include "errores.hpp"

namespace {

// Quita espacios, tabulaciones y retornos de carro de los dos extremos.
std::string recortar(const std::string& texto) {
    std::size_t inicio = 0;
    std::size_t fin = texto.size();
    const auto es_blanco = [](char c) {
        return c == ' ' || c == '\t' || c == '\r' || c == '\n';
    };
    while (inicio < fin && es_blanco(texto[inicio])) ++inicio;
    while (fin > inicio && es_blanco(texto[fin - 1])) --fin;
    return texto.substr(inicio, fin - inicio);
}

// Intenta convertir una celda a double. Devuelve false si esta vacia o si sobran
// caracteres (por ejemplo "12abc"), de modo que un texto nunca pasa por numero.
bool intentar_convertir(const std::string& celda, double& destino) {
    const std::string limpia = recortar(celda);
    if (limpia.empty()) return false;

    const char* principio = limpia.c_str();
    char* fin = nullptr;
    const double valor = std::strtod(principio, &fin);
    if (fin != principio + limpia.size()) return false;

    destino = valor;
    return true;
}

// Separa el texto completo en lineas, descartando las que quedan vacias.
// Se guarda el numero de linea original para que los mensajes de error apunten
// a lo que la persona ve en su editor.
struct LineaCsv {
    std::string texto;
    std::size_t numero_en_archivo;  // 1 = primera linea del archivo
};

std::vector<LineaCsv> separar_lineas(const std::string& contenido) {
    std::vector<LineaCsv> lineas;
    std::string actual;
    std::size_t numero = 1;

    for (const char c : contenido) {
        if (c == '\n') {
            const std::string limpia = recortar(actual);
            if (!limpia.empty()) lineas.push_back({limpia, numero});
            actual.clear();
            ++numero;
        } else {
            actual += c;
        }
    }
    const std::string limpia = recortar(actual);
    if (!limpia.empty()) lineas.push_back({limpia, numero});

    return lineas;
}

// Elige el separador mirando la primera linea: gana el que aparezca mas veces.
char detectar_separador(const std::string& primera_linea) {
    const char candidatos[] = {',', ';', '\t'};
    char mejor = ',';
    std::size_t mejor_cuenta = 0;

    for (const char candidato : candidatos) {
        std::size_t cuenta = 0;
        for (const char c : primera_linea) {
            if (c == candidato) ++cuenta;
        }
        if (cuenta > mejor_cuenta) {
            mejor_cuenta = cuenta;
            mejor = candidato;
        }
    }
    return mejor;
}

std::vector<std::string> separar_celdas(const std::string& linea, char separador) {
    std::vector<std::string> celdas;
    std::string actual;
    for (const char c : linea) {
        if (c == separador) {
            celdas.push_back(recortar(actual));
            actual.clear();
        } else {
            actual += c;
        }
    }
    celdas.push_back(recortar(actual));
    return celdas;
}

}  // namespace

EntradaCalculo leer_csv(const std::string& ruta) {
    const std::string contenido = leer_archivo_texto(ruta);
    const std::vector<LineaCsv> lineas = separar_lineas(contenido);

    if (lineas.empty()) {
        throw ErrorNucleo(CodigoSalida::VALIDACION,
                          "El archivo CSV esta vacio: no contiene ninguna fila de datos");
    }

    const char separador = detectar_separador(lineas.front().texto);

    // Deteccion de encabezado: si alguna celda de la primera fila no es numerica,
    // tratamos la fila completa como los nombres de los equipos.
    const std::vector<std::string> primera = separar_celdas(lineas.front().texto, separador);
    bool primera_es_encabezado = false;
    for (const std::string& celda : primera) {
        double descartado = 0.0;
        if (!intentar_convertir(celda, descartado)) {
            primera_es_encabezado = true;
            break;
        }
    }

    EntradaCalculo entrada;
    std::size_t indice_primera_fila_datos = 0;

    if (primera_es_encabezado) {
        entrada.equipos = primera;
        indice_primera_fila_datos = 1;
    }

    for (std::size_t k = indice_primera_fila_datos; k < lineas.size(); ++k) {
        const std::vector<std::string> celdas = separar_celdas(lineas[k].texto, separador);
        std::vector<double> fila;
        fila.reserve(celdas.size());

        for (std::size_t c = 0; c < celdas.size(); ++c) {
            double valor = 0.0;
            if (!intentar_convertir(celdas[c], valor)) {
                throw ErrorNucleo(
                    CodigoSalida::ENTRADA,
                    "La celda de la linea " + std::to_string(lineas[k].numero_en_archivo) +
                        ", columna " + std::to_string(c + 1) +
                        " del CSV no es un numero valido: " + celdas[c]);
            }
            fila.push_back(valor);
        }
        entrada.potencias_w.push_back(std::move(fila));
    }

    if (entrada.potencias_w.empty()) {
        throw ErrorNucleo(CodigoSalida::VALIDACION,
                          "El archivo CSV solo tiene encabezado: no hay filas de datos");
    }

    // Si hay encabezado, su cantidad de nombres debe coincidir con las columnas.
    if (!entrada.equipos.empty() &&
        entrada.equipos.size() != entrada.potencias_w.front().size()) {
        throw ErrorNucleo(CodigoSalida::VALIDACION,
                          "El encabezado tiene " + std::to_string(entrada.equipos.size()) +
                              " nombres pero la primera fila de datos tiene " +
                              std::to_string(entrada.potencias_w.front().size()) +
                              " columnas");
    }

    return entrada;
}
