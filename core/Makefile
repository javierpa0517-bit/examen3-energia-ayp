# Makefile del nucleo de calculo (C++17).
#
#   mingw32-make            compila bin/nucleo_energia
#   mingw32-make limpiar    borra los objetos y el ejecutable
#   mingw32-make probar     compila y corre el caso de verificacion
#
# En Linux o macOS se usa "make" en vez de "mingw32-make".

CXX      := g++
CXXFLAGS := -std=c++17 -Wall -Wextra -O2
# Enlazado estatico: el .exe no depende de las DLL de MinGW, asi que funciona
# en cualquier maquina y la app de Python puede invocarlo sin tocar el PATH.
LDFLAGS  := -static

SRC_DIR := src
OBJ_DIR := obj
BIN_DIR := bin

# Separador de rutas y extension dependen del sistema: en Windows el make de
# MinGW ejecuta las ordenes con cmd.exe, que no acepta rutas con "/".
ifeq ($(OS),Windows_NT)
    EJECUTABLE := $(BIN_DIR)/nucleo_energia.exe
    EJE_CMD    := $(BIN_DIR)\nucleo_energia.exe
    BORRAR     := del /Q
    DATOS      := ..\data\caso_verificacion.csv
else
    EJECUTABLE := $(BIN_DIR)/nucleo_energia
    EJE_CMD    := ./$(BIN_DIR)/nucleo_energia
    BORRAR     := rm -f
    DATOS      := ../data/caso_verificacion.csv
endif

FUENTES := $(wildcard $(SRC_DIR)/*.cpp)
OBJETOS := $(patsubst $(SRC_DIR)/%.cpp,$(OBJ_DIR)/%.o,$(FUENTES))

.PHONY: compilar limpiar probar

compilar: $(EJECUTABLE)

# Enlazado final.
$(EJECUTABLE): $(OBJETOS)
	$(CXX) $(CXXFLAGS) $(OBJETOS) -o $@ $(LDFLAGS)

# Compilacion de cada unidad por separado: al cambiar un solo .cpp no se
# recompila todo. Los .hpp van como dependencia para que un cambio de cabecera
# tambien dispare la recompilacion.
$(OBJ_DIR)/%.o: $(SRC_DIR)/%.cpp $(wildcard $(SRC_DIR)/*.hpp)
	$(CXX) $(CXXFLAGS) -c $< -o $@

limpiar:
	-$(BORRAR) $(subst /,$(if $(filter Windows_NT,$(OS)),\,/),$(OBJETOS))
	-$(BORRAR) $(subst /,$(if $(filter Windows_NT,$(OS)),\,/),$(EJECUTABLE))

probar: compilar
	$(EJE_CMD) $(DATOS) --dt 1 --tarifa 800
