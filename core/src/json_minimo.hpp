// json_minimo.hpp - Lector y utilidades de escritura para un subconjunto de JSON.
//
// Por que un parser propio y no una libreria (nlohmann/json, RapidJSON...):
// el nucleo debe compilar con un solo comando g++ en cualquier maquina, sin
// descargar nada ni configurar rutas de inclusion. El subconjunto que
// soportamos (objetos, arreglos, numeros, cadenas, true/false/null) cubre de
// sobra el contrato de intercambio definido en el README.
#ifndef JSON_MINIMO_HPP
#define JSON_MINIMO_HPP

#include <string>
#include <utility>
#include <vector>

// Un valor JSON ya interpretado. Los objetos guardan sus claves en un vector de
// pares en vez de un mapa para conservar el orden en que aparecieron, lo que
// hace los mensajes de error mas predecibles.
class ValorJson {
public:
    enum class Tipo { NULO, BOOLEANO, NUMERO, CADENA, ARREGLO, OBJETO };

    ValorJson() : tipo_(Tipo::NULO) {}

    static ValorJson crear_nulo();
    static ValorJson crear_booleano(bool valor);
    static ValorJson crear_numero(double valor);
    static ValorJson crear_cadena(std::string valor);
    static ValorJson crear_arreglo(std::vector<ValorJson> elementos);
    static ValorJson crear_objeto(std::vector<std::pair<std::string, ValorJson>> campos);

    Tipo tipo() const { return tipo_; }
    bool es_nulo() const { return tipo_ == Tipo::NULO; }
    bool es_booleano() const { return tipo_ == Tipo::BOOLEANO; }
    bool es_numero() const { return tipo_ == Tipo::NUMERO; }
    bool es_cadena() const { return tipo_ == Tipo::CADENA; }
    bool es_arreglo() const { return tipo_ == Tipo::ARREGLO; }
    bool es_objeto() const { return tipo_ == Tipo::OBJETO; }

    // Accesores tipados. Lanzan ErrorNucleo(ENTRADA) si el tipo no corresponde,
    // nombrando el campo para que el mensaje sea util.
    bool booleano_valor(const std::string& contexto = "") const;
    double numero_valor(const std::string& contexto = "") const;
    const std::string& cadena_valor(const std::string& contexto = "") const;
    const std::vector<ValorJson>& elementos(const std::string& contexto = "") const;

    // Busqueda de campo en un objeto. Devuelve nullptr si no existe, lo que deja
    // al llamador decidir si el campo era obligatorio u opcional.
    const ValorJson* buscar(const std::string& clave) const;

private:
    Tipo tipo_;
    bool  booleano_ = false;
    double numero_  = 0.0;
    std::string cadena_;
    std::vector<ValorJson> arreglo_;
    std::vector<std::pair<std::string, ValorJson>> objeto_;
};

// Interpreta un documento JSON completo. Lanza ErrorNucleo(ENTRADA) con la
// posicion exacta del problema si el texto esta mal formado.
ValorJson analizar_json(const std::string& texto);

// Escapa una cadena para incrustarla entre comillas en un JSON de salida.
std::string escapar_cadena_json(const std::string& texto);

// Convierte un double a su representacion JSON mas corta que no pierde
// precision. Lanza ErrorNucleo(SALIDA) si el valor no es finito, porque NaN e
// Infinity no existen en JSON y producirian un archivo que nadie puede leer.
std::string formatear_numero_json(double valor);

#endif  // JSON_MINIMO_HPP
