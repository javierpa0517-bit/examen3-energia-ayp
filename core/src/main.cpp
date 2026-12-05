// main.cpp - Programa de consola del nucleo de calculo.
//
// Uso:
//   nucleo_energia <entrada.(json|csv)> [-o salida.json] [--dt horas] [--tarifa cop]
//
// Lee la submatriz ya seleccionada, valida, calcula energia y costo, y escribe un
// JSON. Si todo sale bien termina con codigo 0; cualquier problema produce un JSON
// de error en la salida estandar, un mensaje legible en la salida de error y un
// codigo distinto de cero (ver errores.hpp).
#include <cstdlib>
#include <exception>
#include <iostream>
#include <string>

#include "archivo.hpp"
#include "calculos.hpp"
#include "errores.hpp"
#include "lector_entrada.hpp"
#include "modelo.hpp"
#include "serializacion.hpp"
#include "validacion.hpp"

namespace {

// Opciones ya interpretadas de la linea de comandos.
struct Opciones {
    std::string ruta_entrada;
    std::string ruta_salida;   // vacia = escribir en la salida estandar
    double delta_t_horas  = 0.0;
    double tarifa_cop_kwh = 0.0;
    bool trae_delta_t = false;
    bool trae_tarifa  = false;
    bool pidio_ayuda  = false;
};

const char* const TEXTO_AYUDA =
    "nucleo_energia - calculo de energia y costo electrico\n"
    "\n"
    "Uso:\n"
    "  nucleo_energia <entrada> [-o <salida.json>] [--dt <horas>] [--tarifa <cop_kwh>]\n"
    "\n"
    "Argumentos:\n"
    "  <entrada>            Archivo .json (matriz + delta_t + tarifa) o .csv (solo\n"
    "                       la matriz; delta_t y tarifa deben darse por bandera).\n"
    "  -o, --salida RUTA    Archivo donde escribir el JSON. Sin esta bandera el\n"
    "                       resultado se imprime en la salida estandar.\n"
    "      --dt HORAS       Duracion de cada intervalo, en horas. Debe ser > 0.\n"
    "      --tarifa COP     Precio de la energia en COP/kWh. Debe ser >= 0.\n"
    "  -h, --help           Muestra esta ayuda.\n"
    "\n"
    "Las banderas --dt y --tarifa tienen prioridad sobre los valores del JSON.\n"
    "\n"
    "Codigos de salida: 0 exito, 1 uso, 2 entrada, 3 validacion, 4 salida.\n";

// Convierte el argumento de una bandera numerica, exigiendo que se consuma entero.
double leer_numero_de_bandera(const std::string& bandera, const std::string& texto) {
    const char* principio = texto.c_str();
    char* fin = nullptr;
    const double valor = std::strtod(principio, &fin);
    if (texto.empty() || fin != principio + texto.size()) {
        throw ErrorNucleo(CodigoSalida::USO,
                          "El valor de la bandera " + bandera + " no es un numero: " +
                              texto);
    }
    return valor;
}

// Toma el argumento que sigue a una bandera, comprobando que exista.
std::string siguiente_argumento(int argc, char** argv, int& i, const std::string& bandera) {
    if (i + 1 >= argc) {
        throw ErrorNucleo(CodigoSalida::USO,
                          "La bandera " + bandera + " necesita un valor a continuacion");
    }
    return std::string(argv[++i]);
}

Opciones interpretar_argumentos(int argc, char** argv) {
    Opciones opciones;

    for (int i = 1; i < argc; ++i) {
        const std::string argumento(argv[i]);

        if (argumento == "-h" || argumento == "--help") {
            opciones.pidio_ayuda = true;
            return opciones;
        }
        if (argumento == "-o" || argumento == "--salida") {
            opciones.ruta_salida = siguiente_argumento(argc, argv, i, argumento);
        } else if (argumento == "--dt" || argumento == "--delta-t") {
            opciones.delta_t_horas =
                leer_numero_de_bandera(argumento, siguiente_argumento(argc, argv, i, argumento));
            opciones.trae_delta_t = true;
        } else if (argumento == "--tarifa") {
            opciones.tarifa_cop_kwh =
                leer_numero_de_bandera(argumento, siguiente_argumento(argc, argv, i, argumento));
            opciones.trae_tarifa = true;
        } else if (!argumento.empty() && argumento[0] == '-') {
            throw ErrorNucleo(CodigoSalida::USO, "Bandera no reconocida: " + argumento);
        } else if (opciones.ruta_entrada.empty()) {
            opciones.ruta_entrada = argumento;
        } else {
            throw ErrorNucleo(CodigoSalida::USO,
                              "Se recibio mas de un archivo de entrada (" +
                                  opciones.ruta_entrada + " y " + argumento + ")");
        }
    }

    if (opciones.ruta_entrada.empty()) {
        throw ErrorNucleo(CodigoSalida::USO,
                          "Falta el archivo de entrada. Use -h para ver la ayuda");
    }
    return opciones;
}

}  // namespace

int main(int argc, char** argv) {
    try {
        const Opciones opciones = interpretar_argumentos(argc, argv);

        if (opciones.pidio_ayuda) {
            std::cout << TEXTO_AYUDA;
            return static_cast<int>(CodigoSalida::EXITO);
        }

        EntradaCalculo entrada = leer_entrada(opciones.ruta_entrada);

        // Las banderas pisan lo que venga en el archivo: asi las pruebas pueden
        // reutilizar un mismo CSV con distintos valores de delta_t y tarifa.
        if (opciones.trae_delta_t) {
            entrada.delta_t_horas = opciones.delta_t_horas;
            entrada.trae_delta_t = true;
        }
        if (opciones.trae_tarifa) {
            entrada.tarifa_cop_kwh = opciones.tarifa_cop_kwh;
            entrada.trae_tarifa = true;
        }

        // Faltar es distinto de ser invalido: si el dato no llego por ningun lado,
        // el problema es de uso, no de validacion del dominio.
        if (!entrada.trae_delta_t) {
            throw ErrorNucleo(CodigoSalida::USO,
                              "No se indico la duracion del intervalo: agregue --dt "
                              "<horas> o el campo delta_t_horas en el JSON");
        }
        if (!entrada.trae_tarifa) {
            throw ErrorNucleo(CodigoSalida::USO,
                              "No se indico la tarifa: agregue --tarifa <cop_kwh> o el "
                              "campo tarifa_cop_kwh en el JSON");
        }

        validar_entrada(entrada);

        const ResultadoCalculo resultado = calcular(entrada);
        const std::string json = serializar_resultado(entrada, resultado);

        if (opciones.ruta_salida.empty()) {
            std::cout << json;
        } else {
            escribir_archivo_texto(opciones.ruta_salida, json);
        }
        return static_cast<int>(CodigoSalida::EXITO);

    } catch (const ErrorNucleo& error) {
        // El JSON de error va a la salida estandar (es lo que lee la capa Python) y
        // el mensaje legible a la salida de error (es lo que lee la persona).
        std::cout << serializar_error(error.codigo(), error.what());
        std::cerr << "Error: " << error.what() << "\n";
        return error.codigo_entero();

    } catch (const std::exception& error) {
        std::cout << serializar_error(CodigoSalida::ENTRADA, error.what());
        std::cerr << "Error inesperado: " << error.what() << "\n";
        return static_cast<int>(CodigoSalida::ENTRADA);
    }
}
