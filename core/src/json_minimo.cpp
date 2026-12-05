#include "json_minimo.hpp"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <string>

#include "errores.hpp"

// ---------------------------------------------------------------------------
// Constructores con nombre
// ---------------------------------------------------------------------------

ValorJson ValorJson::crear_nulo() { return ValorJson(); }

ValorJson ValorJson::crear_booleano(bool valor) {
    ValorJson v;
    v.tipo_ = Tipo::BOOLEANO;
    v.booleano_ = valor;
    return v;
}

ValorJson ValorJson::crear_numero(double valor) {
    ValorJson v;
    v.tipo_ = Tipo::NUMERO;
    v.numero_ = valor;
    return v;
}

ValorJson ValorJson::crear_cadena(std::string valor) {
    ValorJson v;
    v.tipo_ = Tipo::CADENA;
    v.cadena_ = std::move(valor);
    return v;
}

ValorJson ValorJson::crear_arreglo(std::vector<ValorJson> elementos) {
    ValorJson v;
    v.tipo_ = Tipo::ARREGLO;
    v.arreglo_ = std::move(elementos);
    return v;
}

ValorJson ValorJson::crear_objeto(std::vector<std::pair<std::string, ValorJson>> campos) {
    ValorJson v;
    v.tipo_ = Tipo::OBJETO;
    v.objeto_ = std::move(campos);
    return v;
}

// ---------------------------------------------------------------------------
// Accesores tipados
// ---------------------------------------------------------------------------

namespace {

std::string nombre_tipo(ValorJson::Tipo tipo) {
    switch (tipo) {
        case ValorJson::Tipo::NULO:     return "nulo";
        case ValorJson::Tipo::BOOLEANO: return "booleano";
        case ValorJson::Tipo::NUMERO:   return "numero";
        case ValorJson::Tipo::CADENA:   return "cadena";
        case ValorJson::Tipo::ARREGLO:  return "arreglo";
        case ValorJson::Tipo::OBJETO:   return "objeto";
    }
    return "desconocido";
}

[[noreturn]] void fallar_tipo(const std::string& contexto,
                              const std::string& esperado,
                              ValorJson::Tipo obtenido) {
    const std::string donde = contexto.empty() ? std::string() : " en '" + contexto + "'";
    throw ErrorNucleo(CodigoSalida::ENTRADA,
                      "Se esperaba un " + esperado + donde + " pero se encontro un " +
                          nombre_tipo(obtenido));
}

}  // namespace

bool ValorJson::booleano_valor(const std::string& contexto) const {
    if (!es_booleano()) fallar_tipo(contexto, "booleano", tipo_);
    return booleano_;
}

double ValorJson::numero_valor(const std::string& contexto) const {
    if (!es_numero()) fallar_tipo(contexto, "numero", tipo_);
    return numero_;
}

const std::string& ValorJson::cadena_valor(const std::string& contexto) const {
    if (!es_cadena()) fallar_tipo(contexto, "cadena", tipo_);
    return cadena_;
}

const std::vector<ValorJson>& ValorJson::elementos(const std::string& contexto) const {
    if (!es_arreglo()) fallar_tipo(contexto, "arreglo", tipo_);
    return arreglo_;
}

const ValorJson* ValorJson::buscar(const std::string& clave) const {
    if (!es_objeto()) return nullptr;
    for (const auto& campo : objeto_) {
        if (campo.first == clave) return &campo.second;
    }
    return nullptr;
}

// ---------------------------------------------------------------------------
// Analizador descendente recursivo
// ---------------------------------------------------------------------------

namespace {

class Analizador {
public:
    explicit Analizador(const std::string& texto) : t_(texto), i_(0) {}

    ValorJson analizar_documento() {
        saltar_espacios();
        if (i_ >= t_.size()) {
            throw ErrorNucleo(CodigoSalida::ENTRADA, "El archivo JSON esta vacio");
        }
        ValorJson valor = analizar_valor();
        saltar_espacios();
        if (i_ != t_.size()) fallar("sobran caracteres despues del valor JSON");
        return valor;
    }

private:
    const std::string& t_;
    std::size_t i_;

    [[noreturn]] void fallar(const std::string& motivo) const {
        throw ErrorNucleo(CodigoSalida::ENTRADA,
                          "JSON invalido en la posicion " + std::to_string(i_) + ": " +
                              motivo);
    }

    void saltar_espacios() {
        while (i_ < t_.size()) {
            const char c = t_[i_];
            if (c == ' ' || c == '\t' || c == '\n' || c == '\r') {
                ++i_;
            } else {
                break;
            }
        }
    }

    char actual() const {
        if (i_ >= t_.size()) fallar("fin de archivo inesperado");
        return t_[i_];
    }

    void consumir(char esperado) {
        if (actual() != esperado) {
            fallar(std::string("se esperaba el caracter ") + esperado);
        }
        ++i_;
    }

    void consumir_literal(const char* literal) {
        const std::string esperado(literal);
        if (t_.compare(i_, esperado.size(), esperado) != 0) {
            fallar("se esperaba el literal " + esperado);
        }
        i_ += esperado.size();
    }

    ValorJson analizar_valor() {
        switch (actual()) {
            case '{': return analizar_objeto();
            case '[': return analizar_arreglo();
            case '"': return ValorJson::crear_cadena(analizar_cadena());
            case 't': consumir_literal("true");  return ValorJson::crear_booleano(true);
            case 'f': consumir_literal("false"); return ValorJson::crear_booleano(false);
            case 'n': consumir_literal("null");  return ValorJson::crear_nulo();
            default:  return ValorJson::crear_numero(analizar_numero());
        }
    }

    ValorJson analizar_objeto() {
        consumir('{');
        std::vector<std::pair<std::string, ValorJson>> campos;
        saltar_espacios();
        if (actual() == '}') {
            ++i_;
            return ValorJson::crear_objeto(std::move(campos));
        }

        while (true) {
            saltar_espacios();
            std::string clave = analizar_cadena();
            saltar_espacios();
            consumir(':');
            saltar_espacios();
            campos.emplace_back(std::move(clave), analizar_valor());
            saltar_espacios();
            if (actual() == ',') {
                ++i_;
                continue;
            }
            consumir('}');
            break;
        }
        return ValorJson::crear_objeto(std::move(campos));
    }

    ValorJson analizar_arreglo() {
        consumir('[');
        std::vector<ValorJson> elementos;
        saltar_espacios();
        if (actual() == ']') {
            ++i_;
            return ValorJson::crear_arreglo(std::move(elementos));
        }

        while (true) {
            saltar_espacios();
            elementos.push_back(analizar_valor());
            saltar_espacios();
            if (actual() == ',') {
                ++i_;
                continue;
            }
            consumir(']');
            break;
        }
        return ValorJson::crear_arreglo(std::move(elementos));
    }

    // Agrega un punto de codigo Unicode a la cadena, codificado en UTF-8.
    static void agregar_utf8(std::string& destino, unsigned long punto) {
        if (punto < 0x80ul) {
            destino += static_cast<char>(punto);
        } else if (punto < 0x800ul) {
            destino += static_cast<char>(0xC0ul | (punto >> 6));
            destino += static_cast<char>(0x80ul | (punto & 0x3Ful));
        } else if (punto < 0x10000ul) {
            destino += static_cast<char>(0xE0ul | (punto >> 12));
            destino += static_cast<char>(0x80ul | ((punto >> 6) & 0x3Ful));
            destino += static_cast<char>(0x80ul | (punto & 0x3Ful));
        } else {
            destino += static_cast<char>(0xF0ul | (punto >> 18));
            destino += static_cast<char>(0x80ul | ((punto >> 12) & 0x3Ful));
            destino += static_cast<char>(0x80ul | ((punto >> 6) & 0x3Ful));
            destino += static_cast<char>(0x80ul | (punto & 0x3Ful));
        }
    }

    unsigned long analizar_cuatro_hex() {
        if (i_ + 4 > t_.size()) fallar("escape Unicode incompleto");
        unsigned long valor = 0;
        for (int k = 0; k < 4; ++k) {
            const char c = t_[i_ + static_cast<std::size_t>(k)];
            valor <<= 4;
            if (c >= '0' && c <= '9') {
                valor |= static_cast<unsigned long>(c - '0');
            } else if (c >= 'a' && c <= 'f') {
                valor |= static_cast<unsigned long>(c - 'a' + 10);
            } else if (c >= 'A' && c <= 'F') {
                valor |= static_cast<unsigned long>(c - 'A' + 10);
            } else {
                fallar("digito hexadecimal invalido en un escape Unicode");
            }
        }
        i_ += 4;
        return valor;
    }

    std::string analizar_cadena() {
        consumir('"');
        std::string salida;
        while (true) {
            if (i_ >= t_.size()) fallar("cadena sin cerrar");
            const char c = t_[i_];

            if (c == '"') {
                ++i_;
                break;
            }
            if (c != '\\') {
                salida += c;
                ++i_;
                continue;
            }

            ++i_;  // consumir la barra invertida
            if (i_ >= t_.size()) fallar("secuencia de escape incompleta");
            const char escape = t_[i_++];
            switch (escape) {
                case '"':  salida += '"';  break;
                case '\\': salida += '\\'; break;
                case '/':  salida += '/';  break;
                case 'b':  salida += '\b'; break;
                case 'f':  salida += '\f'; break;
                case 'n':  salida += '\n'; break;
                case 'r':  salida += '\r'; break;
                case 't':  salida += '\t'; break;
                case 'u': {
                    unsigned long punto = analizar_cuatro_hex();
                    // Par subrogado: los caracteres fuera del plano basico se
                    // escriben como dos escapes Unicode consecutivos.
                    if (punto >= 0xD800ul && punto <= 0xDBFFul && i_ + 1 < t_.size() &&
                        t_[i_] == '\\' && t_[i_ + 1] == 'u') {
                        const std::size_t respaldo = i_;
                        i_ += 2;
                        const unsigned long bajo = analizar_cuatro_hex();
                        if (bajo >= 0xDC00ul && bajo <= 0xDFFFul) {
                            punto = 0x10000ul + ((punto - 0xD800ul) << 10) +
                                    (bajo - 0xDC00ul);
                        } else {
                            i_ = respaldo;  // no era un par valido: dejarlo como estaba
                        }
                    }
                    agregar_utf8(salida, punto);
                    break;
                }
                default:
                    fallar("secuencia de escape no reconocida");
            }
        }
        return salida;
    }

    double analizar_numero() {
        const std::size_t inicio = i_;
        if (i_ < t_.size() && (t_[i_] == '-' || t_[i_] == '+')) ++i_;
        while (i_ < t_.size() && t_[i_] >= '0' && t_[i_] <= '9') ++i_;
        if (i_ < t_.size() && t_[i_] == '.') {
            ++i_;
            while (i_ < t_.size() && t_[i_] >= '0' && t_[i_] <= '9') ++i_;
        }
        if (i_ < t_.size() && (t_[i_] == 'e' || t_[i_] == 'E')) {
            ++i_;
            if (i_ < t_.size() && (t_[i_] == '-' || t_[i_] == '+')) ++i_;
            while (i_ < t_.size() && t_[i_] >= '0' && t_[i_] <= '9') ++i_;
        }

        const std::string texto = t_.substr(inicio, i_ - inicio);
        if (texto.empty()) {
            i_ = inicio;
            fallar("se esperaba un valor JSON");
        }

        const char* principio = texto.c_str();
        char* fin = nullptr;
        const double valor = std::strtod(principio, &fin);
        if (fin != principio + texto.size()) {
            i_ = inicio;
            fallar("numero mal formado: " + texto);
        }
        return valor;
    }
};

}  // namespace

ValorJson analizar_json(const std::string& texto) {
    return Analizador(texto).analizar_documento();
}

// ---------------------------------------------------------------------------
// Utilidades de escritura
// ---------------------------------------------------------------------------

std::string escapar_cadena_json(const std::string& texto) {
    std::string salida;
    salida.reserve(texto.size() + 2);
    for (const char c : texto) {
        switch (c) {
            case '"':  salida += "\\\""; break;
            case '\\': salida += "\\\\"; break;
            case '\b': salida += "\\b";  break;
            case '\f': salida += "\\f";  break;
            case '\n': salida += "\\n";  break;
            case '\r': salida += "\\r";  break;
            case '\t': salida += "\\t";  break;
            default:
                // Los caracteres de control deben ir escapados; el resto, incluido
                // cualquier byte de una secuencia UTF-8, pasa tal cual.
                if (static_cast<unsigned char>(c) < 0x20u) {
                    char tope[8];
                    std::snprintf(tope, sizeof(tope), "\\u%04x",
                                  static_cast<unsigned>(static_cast<unsigned char>(c)));
                    salida += tope;
                } else {
                    salida += c;
                }
        }
    }
    return salida;
}

std::string formatear_numero_json(double valor) {
    if (!std::isfinite(valor)) {
        throw ErrorNucleo(CodigoSalida::SALIDA,
                          "Se intento escribir un numero no finito (NaN o infinito) en "
                          "el JSON de salida");
    }

    // Primero probamos con 15 cifras significativas, que es lo que da la
    // representacion corta y legible (0.1 se escribe "0.1"). Si al volver a leerla
    // no se recupera exactamente el mismo double, usamos 17 cifras, que siempre
    // bastan para un ida y vuelta exacto en doble precision.
    char tope[64];
    std::snprintf(tope, sizeof(tope), "%.15g", valor);
    if (std::strtod(tope, nullptr) != valor) {
        std::snprintf(tope, sizeof(tope), "%.17g", valor);
    }
    return std::string(tope);
}
