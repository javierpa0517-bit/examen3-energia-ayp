// archivo.hpp - Lectura y escritura de archivos de texto completos.
#ifndef ARCHIVO_HPP
#define ARCHIVO_HPP

#include <string>

// Lee todo el archivo a una cadena. Quita la marca BOM de UTF-8 si esta presente,
// porque algunos editores de Windows la agregan y rompe tanto el parser JSON como
// la deteccion de la primera celda del CSV.
// Lanza ErrorNucleo(ENTRADA) si el archivo no existe o no se puede leer.
std::string leer_archivo_texto(const std::string& ruta);

// Escribe la cadena completa al archivo indicado.
// Lanza ErrorNucleo(SALIDA) si no se puede escribir.
void escribir_archivo_texto(const std::string& ruta, const std::string& contenido);

#endif  // ARCHIVO_HPP
