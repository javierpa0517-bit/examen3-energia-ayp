// errores.hpp - Codigos de salida y excepcion unica del nucleo.
#ifndef ERRORES_HPP
#define ERRORES_HPP

#include <stdexcept>
#include <string>

// Codigos con los que termina el proceso. Forman parte del contrato con la capa
// Python: cualquier valor distinto de EXITO significa que NO se produjo un
// resultado valido y que el JSON emitido es un JSON de error.
enum class CodigoSalida : int {
    EXITO      = 0,  // el calculo termino bien y se escribio el resultado
    USO        = 1,  // argumentos de linea de comandos mal formados
    ENTRADA    = 2,  // no se pudo leer o interpretar el archivo de entrada
    VALIDACION = 3,  // los datos se leyeron, pero violan una regla del dominio
    SALIDA     = 4   // no se pudo escribir el archivo de resultado
};

// Excepcion unica del nucleo: transporta el mensaje para la persona que usa el
// programa y el codigo con el que debe terminar el proceso. Todas las capas la
// lanzan; solo main() la atrapa. Asi el manejo de errores queda en un solo sitio.
class ErrorNucleo : public std::runtime_error {
public:
    ErrorNucleo(CodigoSalida codigo, const std::string& mensaje)
        : std::runtime_error(mensaje), codigo_(codigo) {}

    CodigoSalida codigo() const noexcept { return codigo_; }
    int codigo_entero() const noexcept { return static_cast<int>(codigo_); }

private:
    CodigoSalida codigo_;
};

#endif  // ERRORES_HPP
