"""Interfaz gráfica (Tkinter + Matplotlib).

Esta capa solo coordina: atiende los eventos de los botones, le pide a
:class:`ModeloDatos` la submatriz, se la pasa a :class:`PuenteNucleo` y muestra
lo que el núcleo C++ devolvió. **No calcula energía, costo ni potencia total.**

Cada manejador de evento se llama ``_al_<accion>`` para que sea evidente, al
leer el archivo, qué botón dispara qué operación.
"""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import matplotlib

matplotlib.use("TkAgg")  # debe fijarse antes de importar el lienzo de Tk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402

import exportacion  # noqa: E402
from modelo_datos import ErrorDatos, ModeloDatos, Seleccion  # noqa: E402
from puente_nucleo import ErrorNucleo, PuenteNucleo  # noqa: E402

MODO_EXPLICITA = "explicita"
MODO_CORTE = "corte"
MODO_MASCARA = "mascara"


class App(tk.Tk):
    """Ventana principal de la aplicación."""

    def __init__(self) -> None:
        super().__init__()
        self.title("Examen 3 - Energía y costo eléctrico")

        # El tamaño se deduce de la pantalla en vez de fijarlo: con escalado de
        # Windows al 125 % o en un portátil pequeño, una ventana de tamaño fijo
        # se sale del borde y deja botones y columnas fuera de vista.
        ancho = min(1280, self.winfo_screenwidth() - 100)
        alto = min(900, self.winfo_screenheight() - 70)
        self.geometry(f"{ancho}x{alto}+40+20")
        self.minsize(940, 620)

        # --- Estado de la aplicación ---
        self._modelo = ModeloDatos()
        self._puente = PuenteNucleo()
        self._seleccion_actual: Seleccion | None = None
        self._resultado_actual: dict | None = None
        # Dos ranuras para la comparación: cada una guarda (selección, resultado).
        self._ranuras: dict[str, tuple[Seleccion, dict] | None] = {"A": None, "B": None}

        self._modo = tk.StringVar(value=MODO_EXPLICITA)
        self._construir_interfaz()

        if self._puente.disponible:
            self._informar("Listo. Cargue un archivo CSV para empezar.")
        else:
            self._informar(
                "No se encontró el núcleo C++ compilado. Ejecute 'mingw32-make' "
                "en la carpeta core antes de calcular."
            )

    # ==================================================================
    # Construcción de la interfaz
    # ==================================================================

    def _construir_interfaz(self) -> None:
        self.grid_rowconfigure(1, weight=3)
        self.grid_rowconfigure(2, weight=3)
        self.grid_columnconfigure(1, weight=3)
        self.grid_columnconfigure(2, weight=2)

        self._construir_barra_superior()
        self._construir_panel_seleccion()
        self._construir_panel_submatriz()
        self._construir_panel_resultados()
        self._construir_panel_grafica()
        self._construir_barra_estado()

    def _construir_barra_superior(self) -> None:
        marco = ttk.LabelFrame(self, text="1. Datos y parámetros")
        marco.grid(row=0, column=0, columnspan=3, sticky="ew", padx=8, pady=(8, 4))
        marco.grid_columnconfigure(1, weight=1)

        ttk.Button(marco, text="Cargar CSV...", command=self._al_cargar_csv).grid(
            row=0, column=0, padx=6, pady=6
        )

        self._etiqueta_archivo = ttk.Label(
            marco, text="Ningún archivo cargado", foreground="#555555"
        )
        self._etiqueta_archivo.grid(row=0, column=1, sticky="w", padx=6)

        ttk.Label(marco, text="Δt (horas):").grid(row=0, column=2, padx=(12, 2))
        self._campo_delta_t = ttk.Entry(marco, width=10)
        self._campo_delta_t.insert(0, "1")
        self._campo_delta_t.grid(row=0, column=3, padx=2)

        ttk.Label(marco, text="Tarifa (COP/kWh):").grid(row=0, column=4, padx=(12, 2))
        self._campo_tarifa = ttk.Entry(marco, width=12)
        self._campo_tarifa.insert(0, "800")
        self._campo_tarifa.grid(row=0, column=5, padx=(2, 8))

    def _construir_panel_seleccion(self) -> None:
        contenedor = ttk.Frame(self)
        contenedor.grid(row=1, column=0, sticky="nsew", padx=(8, 4), pady=4)
        contenedor.grid_rowconfigure(1, weight=1)

        # --- Tabla índice <-> nombre de equipo ---
        marco_equipos = ttk.LabelFrame(contenedor, text="2. Equipos (índice ↔ nombre)")
        marco_equipos.grid(row=0, column=0, sticky="ew", pady=(0, 6))

        self._tabla_equipos = ttk.Treeview(
            marco_equipos, columns=("indice", "nombre"), show="headings", height=4
        )
        self._tabla_equipos.heading("indice", text="Índice")
        self._tabla_equipos.heading("nombre", text="Equipo")
        self._tabla_equipos.column("indice", width=60, anchor="center")
        self._tabla_equipos.column("nombre", width=170, anchor="w")
        self._tabla_equipos.pack(fill="both", expand=True, padx=4, pady=4)

        # --- Modo de selección ---
        marco_modo = ttk.LabelFrame(contenedor, text="3. Modo de selección")
        marco_modo.grid(row=1, column=0, sticky="nsew")

        for texto, valor in (
            ("a) Listas explícitas (np.ix_)", MODO_EXPLICITA),
            ("b) Corte inicio:fin:paso", MODO_CORTE),
            ("c) Máscara por umbral de W", MODO_MASCARA),
        ):
            ttk.Radiobutton(
                marco_modo,
                text=texto,
                value=valor,
                variable=self._modo,
                command=self._al_cambiar_modo,
            ).pack(anchor="w", padx=6, pady=1)

        ttk.Separator(marco_modo, orient="horizontal").pack(fill="x", pady=6)

        # Las tres cajas de parámetros viven en el mismo sitio; se muestra solo
        # la del modo activo.
        self._contenedor_campos = ttk.Frame(marco_modo)
        self._contenedor_campos.pack(fill="both", expand=True, padx=4)

        self._marcos_modo = {
            MODO_EXPLICITA: self._crear_campos_explicita(),
            MODO_CORTE: self._crear_campos_corte(),
            MODO_MASCARA: self._crear_campos_mascara(),
        }

        ttk.Button(
            marco_modo, text="▶ Ejecutar núcleo C++", command=self._al_ejecutar
        ).pack(fill="x", padx=6, pady=(10, 4))
        ttk.Button(
            marco_modo, text="Seleccionar todo", command=self._al_restablecer_campos
        ).pack(fill="x", padx=6, pady=(0, 8))

        self._al_cambiar_modo()

    def _crear_campos_explicita(self) -> ttk.Frame:
        marco = ttk.Frame(self._contenedor_campos)
        ttk.Label(marco, text="Filas (separadas por coma):").grid(
            row=0, column=0, sticky="w", pady=2
        )
        self._campo_filas = ttk.Entry(marco, width=24)
        self._campo_filas.grid(row=1, column=0, sticky="ew", pady=(0, 6))

        ttk.Label(marco, text="Columnas (separadas por coma):").grid(
            row=2, column=0, sticky="w", pady=2
        )
        self._campo_columnas = ttk.Entry(marco, width=24)
        self._campo_columnas.grid(row=3, column=0, sticky="ew")

        ttk.Label(
            marco,
            text="El orden se conserva: 2,0 invierte las filas.",
            foreground="#666666",
            wraplength=210,
        ).grid(row=4, column=0, sticky="w", pady=(6, 0))

        marco.grid_columnconfigure(0, weight=1)
        return marco

    def _crear_campos_corte(self) -> ttk.Frame:
        marco = ttk.Frame(self._contenedor_campos)

        ttk.Label(marco, text="Filas  inicio : fin : paso").grid(
            row=0, column=0, columnspan=3, sticky="w", pady=2
        )
        self._campo_fila_inicio = ttk.Entry(marco, width=6)
        self._campo_fila_fin = ttk.Entry(marco, width=6)
        self._campo_fila_paso = ttk.Entry(marco, width=6)
        for columna, campo in enumerate(
            (self._campo_fila_inicio, self._campo_fila_fin, self._campo_fila_paso)
        ):
            campo.grid(row=1, column=columna, padx=2, pady=(0, 6))

        ttk.Label(marco, text="Columnas  inicio : fin : paso").grid(
            row=2, column=0, columnspan=3, sticky="w", pady=2
        )
        self._campo_columna_inicio = ttk.Entry(marco, width=6)
        self._campo_columna_fin = ttk.Entry(marco, width=6)
        self._campo_columna_paso = ttk.Entry(marco, width=6)
        for columna, campo in enumerate(
            (
                self._campo_columna_inicio,
                self._campo_columna_fin,
                self._campo_columna_paso,
            )
        ):
            campo.grid(row=3, column=columna, padx=2)

        ttk.Label(
            marco,
            text="El índice 'fin' queda excluido y el paso debe ser mayor que 0.",
            foreground="#666666",
            wraplength=210,
        ).grid(row=4, column=0, columnspan=3, sticky="w", pady=(6, 0))
        return marco

    def _crear_campos_mascara(self) -> ttk.Frame:
        marco = ttk.Frame(self._contenedor_campos)
        ttk.Label(marco, text="Umbral de potencia total (W):").grid(
            row=0, column=0, sticky="w", pady=2
        )
        self._campo_umbral = ttk.Entry(marco, width=24)
        self._campo_umbral.grid(row=1, column=0, sticky="ew", pady=(0, 6))

        ttk.Label(marco, text="Columnas (separadas por coma):").grid(
            row=2, column=0, sticky="w", pady=2
        )
        self._campo_columnas_mascara = ttk.Entry(marco, width=24)
        self._campo_columnas_mascara.grid(row=3, column=0, sticky="ew")

        ttk.Label(
            marco,
            text="El umbral se compara contra la suma de TODAS las columnas de la "
            "fila original, no de la submatriz.",
            foreground="#666666",
            wraplength=210,
        ).grid(row=4, column=0, sticky="w", pady=(6, 0))

        marco.grid_columnconfigure(0, weight=1)
        return marco

    def _construir_panel_submatriz(self) -> None:
        marco = ttk.LabelFrame(self, text="4. Submatriz seleccionada (W)")
        marco.grid(row=1, column=1, sticky="nsew", padx=4, pady=4)
        marco.grid_rowconfigure(0, weight=1)
        marco.grid_columnconfigure(0, weight=1)

        self._tabla_submatriz = ttk.Treeview(marco, show="headings")
        self._tabla_submatriz.grid(row=0, column=0, sticky="nsew", padx=(4, 0), pady=4)

        barra_v = ttk.Scrollbar(
            marco, orient="vertical", command=self._tabla_submatriz.yview
        )
        barra_v.grid(row=0, column=1, sticky="ns", pady=4)
        barra_h = ttk.Scrollbar(
            marco, orient="horizontal", command=self._tabla_submatriz.xview
        )
        barra_h.grid(row=1, column=0, sticky="ew", padx=(4, 0))
        self._tabla_submatriz.configure(
            yscrollcommand=barra_v.set, xscrollcommand=barra_h.set
        )

    def _construir_panel_resultados(self) -> None:
        marco = ttk.LabelFrame(self, text="5. Resultados (calculados por el núcleo C++)")
        marco.grid(row=1, column=2, sticky="nsew", padx=(4, 8), pady=4)
        marco.grid_rowconfigure(0, weight=1)
        marco.grid_columnconfigure(0, weight=1)

        self._tabla_energias = ttk.Treeview(
            marco, columns=("equipo", "energia"), show="headings", height=5
        )
        self._tabla_energias.heading("equipo", text="Equipo")
        self._tabla_energias.heading("energia", text="E_j (kWh)")
        self._tabla_energias.column("equipo", width=140, anchor="w")
        self._tabla_energias.column("energia", width=110, anchor="e")
        self._tabla_energias.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)

        self._etiqueta_totales = ttk.Label(
            marco,
            text="Energía total: —\nCosto total: —",
            justify="left",
            font=("Segoe UI", 11, "bold"),
        )
        self._etiqueta_totales.grid(row=1, column=0, sticky="w", padx=8, pady=4)

        self._etiqueta_criterio = ttk.Label(
            marco, text="", justify="left", foreground="#555555", wraplength=300
        )
        self._etiqueta_criterio.grid(row=2, column=0, sticky="w", padx=8, pady=(0, 4))

        marco_botones = ttk.Frame(marco)
        marco_botones.grid(row=3, column=0, sticky="ew", padx=4, pady=(0, 6))
        marco_botones.grid_columnconfigure((0, 1), weight=1)

        ttk.Button(
            marco_botones, text="Exportar JSON", command=self._al_exportar_json
        ).grid(row=0, column=0, sticky="ew", padx=2, pady=2)
        ttk.Button(
            marco_botones, text="Exportar CSV", command=self._al_exportar_csv
        ).grid(row=0, column=1, sticky="ew", padx=2, pady=2)
        ttk.Button(
            marco_botones,
            text="Guardar como A",
            command=lambda: self._al_guardar_en_ranura("A"),
        ).grid(row=1, column=0, sticky="ew", padx=2, pady=2)
        ttk.Button(
            marco_botones,
            text="Guardar como B",
            command=lambda: self._al_guardar_en_ranura("B"),
        ).grid(row=1, column=1, sticky="ew", padx=2, pady=2)
        ttk.Button(
            marco_botones, text="Comparar A vs B", command=self._al_comparar
        ).grid(row=2, column=0, columnspan=2, sticky="ew", padx=2, pady=2)

        self._etiqueta_ranuras = ttk.Label(
            marco, text="A: vacía    B: vacía", foreground="#555555"
        )
        self._etiqueta_ranuras.grid(row=4, column=0, sticky="w", padx=8, pady=(0, 6))

    def _construir_panel_grafica(self) -> None:
        marco = ttk.LabelFrame(self, text="6. Potencia total por intervalo (del núcleo)")
        marco.grid(row=2, column=0, columnspan=3, sticky="nsew", padx=8, pady=4)

        self._figura = Figure(figsize=(9, 1.8), dpi=100)
        self._ejes = self._figura.add_subplot(111)
        self._dibujar_grafica_vacia()

        self._lienzo = FigureCanvasTkAgg(self._figura, master=marco)
        self._lienzo.get_tk_widget().pack(fill="both", expand=True, padx=4, pady=4)

    def _construir_barra_estado(self) -> None:
        self._barra_estado = ttk.Label(
            self, text="", relief="sunken", anchor="w", padding=(6, 3)
        )
        self._barra_estado.grid(row=3, column=0, columnspan=3, sticky="ew")

    # ==================================================================
    # Manejadores de eventos
    # ==================================================================

    def _al_cargar_csv(self) -> None:
        """Botón 'Cargar CSV...': lee el archivo y prepara los campos."""
        carpeta_datos = Path(__file__).resolve().parent.parent / "data"
        ruta = filedialog.askopenfilename(
            title="Seleccione el archivo CSV de potencias",
            initialdir=str(carpeta_datos) if carpeta_datos.is_dir() else None,
            filetypes=[("Archivos CSV", "*.csv"), ("Todos los archivos", "*.*")],
        )
        if not ruta:
            return

        try:
            self._modelo.cargar_csv(ruta)
        except ErrorDatos as error:
            self._reportar_error("No se pudo cargar el archivo", error)
            return

        filas, columnas = self._modelo.dimensiones()
        self._etiqueta_archivo.configure(
            text=f"{Path(ruta).name}  ({filas} intervalos × {columnas} equipos)",
            foreground="#000000",
        )

        self._llenar_tabla_equipos()
        self._al_restablecer_campos()
        self._limpiar_resultados()
        self._informar(
            f"Archivo cargado: {filas} intervalos × {columnas} equipos. "
            f"Elija un modo de selección y ejecute el núcleo."
        )

    def _al_cambiar_modo(self) -> None:
        """Radiobutton de modo: muestra solo los campos del modo elegido."""
        for marco in self._marcos_modo.values():
            marco.pack_forget()
        self._marcos_modo[self._modo.get()].pack(fill="both", expand=True)

    def _al_restablecer_campos(self) -> None:
        """Botón 'Seleccionar todo': rellena los campos con la tabla completa."""
        if not self._modelo.cargado:
            self._informar("Cargue un archivo CSV primero.")
            return

        filas, columnas = self._modelo.dimensiones()
        todas_filas = ",".join(str(i) for i in range(filas))
        todas_columnas = ",".join(str(j) for j in range(columnas))

        self._poner_texto(self._campo_filas, todas_filas)
        self._poner_texto(self._campo_columnas, todas_columnas)

        self._poner_texto(self._campo_fila_inicio, "0")
        self._poner_texto(self._campo_fila_fin, str(filas))
        self._poner_texto(self._campo_fila_paso, "1")
        self._poner_texto(self._campo_columna_inicio, "0")
        self._poner_texto(self._campo_columna_fin, str(columnas))
        self._poner_texto(self._campo_columna_paso, "1")

        self._poner_texto(self._campo_columnas_mascara, todas_columnas)
        if not self._campo_umbral.get().strip():
            self._poner_texto(self._campo_umbral, "0")

    def _al_ejecutar(self) -> None:
        """Botón 'Ejecutar núcleo C++': construye la selección y llama al proceso.

        Es el único punto de la aplicación donde se produce un resultado, y lo
        produce el ejecutable en C++.
        """
        if not self._modelo.cargado:
            messagebox.showinfo(
                "Sin datos", "Primero cargue un archivo CSV con las potencias."
            )
            return

        try:
            delta_t = self._leer_numero(self._campo_delta_t, "Δt")
            tarifa = self._leer_numero(self._campo_tarifa, "la tarifa")
            seleccion = self._construir_seleccion()
        except ErrorDatos as error:
            self._reportar_error("Selección inválida", error)
            return

        try:
            resultado = self._puente.ejecutar(seleccion, delta_t, tarifa)
        except ErrorNucleo as error:
            self._reportar_error("El núcleo de cálculo rechazó los datos", error)
            return

        self._seleccion_actual = seleccion
        self._resultado_actual = resultado
        self._mostrar_submatriz(seleccion)
        self._mostrar_resultados(seleccion, resultado)
        self._dibujar_grafica(seleccion, resultado)

        filas, columnas = seleccion.forma
        self._informar(
            f"Núcleo ejecutado sobre {filas} × {columnas}. "
            f"E = {resultado['energia_total_kwh']:g} kWh, "
            f"C = {resultado['costo_total_cop']:,.2f} COP."
        )

    def _al_guardar_en_ranura(self, ranura: str) -> None:
        """Botones 'Guardar como A/B': congela el resultado para comparar."""
        if self._seleccion_actual is None or self._resultado_actual is None:
            messagebox.showinfo(
                "Sin resultado",
                "Ejecute el núcleo antes de guardar una selección para comparar.",
            )
            return

        self._ranuras[ranura] = (self._seleccion_actual, self._resultado_actual)
        self._actualizar_etiqueta_ranuras()
        self._informar(f"Selección guardada en la ranura {ranura}.")

    def _al_comparar(self) -> None:
        """Botón 'Comparar A vs B': abre la ventana de comparación."""
        if self._ranuras["A"] is None or self._ranuras["B"] is None:
            messagebox.showinfo(
                "Faltan selecciones",
                "Guarde una selección en A y otra en B antes de compararlas.\n\n"
                "Flujo: elija un criterio, ejecute el núcleo, pulse 'Guardar como A'; "
                "cambie el criterio, ejecute otra vez y pulse 'Guardar como B'.",
            )
            return

        VentanaComparacion(self, self._ranuras["A"], self._ranuras["B"])

    def _al_exportar_json(self) -> None:
        """Botón 'Exportar JSON'."""
        self._exportar(exportacion.exportar_json, "json", "Archivos JSON")

    def _al_exportar_csv(self) -> None:
        """Botón 'Exportar CSV'."""
        self._exportar(exportacion.exportar_csv, "csv", "Archivos CSV")

    def _exportar(self, funcion, extension: str, descripcion: str) -> None:
        if self._seleccion_actual is None or self._resultado_actual is None:
            messagebox.showinfo(
                "Sin resultado", "Ejecute el núcleo antes de exportar."
            )
            return

        carpeta = Path(__file__).resolve().parent.parent / "salidas"
        ruta = filedialog.asksaveasfilename(
            title=f"Exportar resultados a {extension.upper()}",
            initialdir=str(carpeta),
            initialfile=exportacion.nombre_sugerido("resultado", extension),
            defaultextension=f".{extension}",
            filetypes=[(descripcion, f"*.{extension}")],
        )
        if not ruta:
            return

        try:
            if extension == "json":
                destino = funcion(
                    ruta,
                    self._seleccion_actual,
                    self._resultado_actual,
                    self._modelo.ruta,
                )
            else:
                destino = funcion(ruta, self._seleccion_actual, self._resultado_actual)
        except OSError as error:
            self._reportar_error("No se pudo exportar", error)
            return

        self._informar(f"Resultados exportados a {destino}")

    # ==================================================================
    # Construcción de la selección a partir de los campos
    # ==================================================================

    def _construir_seleccion(self) -> Seleccion:
        """Traduce los campos del modo activo a una llamada del modelo."""
        modo = self._modo.get()

        if modo == MODO_EXPLICITA:
            return self._modelo.seleccion_explicita(
                self._leer_lista_enteros(self._campo_filas, "filas"),
                self._leer_lista_enteros(self._campo_columnas, "columnas"),
            )

        if modo == MODO_CORTE:
            return self._modelo.seleccion_corte(
                self._leer_entero(self._campo_fila_inicio, "el inicio de filas"),
                self._leer_entero(self._campo_fila_fin, "el fin de filas"),
                self._leer_entero(self._campo_fila_paso, "el paso de filas"),
                self._leer_entero(self._campo_columna_inicio, "el inicio de columnas"),
                self._leer_entero(self._campo_columna_fin, "el fin de columnas"),
                self._leer_entero(self._campo_columna_paso, "el paso de columnas"),
            )

        return self._modelo.seleccion_mascara(
            self._leer_numero(self._campo_umbral, "el umbral"),
            self._leer_lista_enteros(self._campo_columnas_mascara, "columnas"),
        )

    @staticmethod
    def _leer_numero(campo: ttk.Entry, etiqueta: str) -> float:
        texto = campo.get().strip().replace(",", ".")
        if not texto:
            raise ErrorDatos(f"Debe indicar un valor para {etiqueta}.")
        try:
            return float(texto)
        except ValueError as error:
            raise ErrorDatos(
                f"El valor de {etiqueta} no es un número: {campo.get()!r}"
            ) from error

    @staticmethod
    def _leer_entero(campo: ttk.Entry, etiqueta: str) -> int:
        texto = campo.get().strip()
        if not texto:
            raise ErrorDatos(f"Debe indicar un valor para {etiqueta}.")
        try:
            return int(texto)
        except ValueError as error:
            raise ErrorDatos(
                f"El valor de {etiqueta} no es un número entero: {texto!r}"
            ) from error

    @staticmethod
    def _leer_lista_enteros(campo: ttk.Entry, etiqueta: str) -> list[int]:
        texto = campo.get().strip()
        if not texto:
            raise ErrorDatos(
                f"La lista de {etiqueta} está vacía: escriba al menos un índice."
            )

        partes = [parte.strip() for parte in texto.replace(";", ",").split(",")]
        partes = [parte for parte in partes if parte]
        if not partes:
            raise ErrorDatos(f"La lista de {etiqueta} está vacía.")

        indices: list[int] = []
        for parte in partes:
            try:
                indices.append(int(parte))
            except ValueError as error:
                raise ErrorDatos(
                    f"En la lista de {etiqueta}, {parte!r} no es un número entero."
                ) from error
        return indices

    # ==================================================================
    # Presentación
    # ==================================================================

    def _llenar_tabla_equipos(self) -> None:
        self._tabla_equipos.delete(*self._tabla_equipos.get_children())
        for indice, nombre in self._modelo.mapa_indice_nombre():
            self._tabla_equipos.insert("", "end", values=(indice, nombre))

    def _mostrar_submatriz(self, seleccion: Seleccion) -> None:
        tabla = self._tabla_submatriz
        tabla.delete(*tabla.get_children())

        columnas = ["intervalo"] + [
            f"c{j}" for j in range(len(seleccion.indices_columnas))
        ]
        tabla.configure(columns=columnas)

        tabla.heading("intervalo", text="Intervalo")
        tabla.column("intervalo", width=90, anchor="center", stretch=False)
        for posicion, nombre in enumerate(seleccion.nombres_equipos):
            clave = f"c{posicion}"
            indice_original = seleccion.indices_columnas[posicion]
            tabla.heading(clave, text=f"[{indice_original}] {nombre}")
            tabla.column(clave, width=110, anchor="e")

        for posicion, indice_fila in enumerate(seleccion.indices_filas):
            valores = [f"[{indice_fila}]"] + [
                f"{valor:g}" for valor in seleccion.submatriz[posicion]
            ]
            tabla.insert("", "end", values=valores)

    def _mostrar_resultados(self, seleccion: Seleccion, resultado: dict) -> None:
        self._tabla_energias.delete(*self._tabla_energias.get_children())
        energias = resultado.get("energia_por_equipo_kwh", [])
        for nombre, energia in zip(seleccion.nombres_equipos, energias):
            self._tabla_energias.insert(
                "", "end", values=(nombre, f"{float(energia):g}")
            )

        energia_total = float(resultado["energia_total_kwh"])
        costo_total = float(resultado["costo_total_cop"])
        self._etiqueta_totales.configure(
            text=(
                f"Energía total: {energia_total:g} kWh\n"
                f"Costo total: {costo_total:,.2f} COP"
            )
        )

        filas, columnas = seleccion.forma
        self._etiqueta_criterio.configure(
            text=(
                f"Dimensiones: {filas} × {columnas}\n"
                f"Criterio: {seleccion.descripcion}"
            )
        )

    def _limpiar_resultados(self) -> None:
        self._seleccion_actual = None
        self._resultado_actual = None
        self._tabla_submatriz.delete(*self._tabla_submatriz.get_children())
        self._tabla_energias.delete(*self._tabla_energias.get_children())
        self._etiqueta_totales.configure(text="Energía total: —\nCosto total: —")
        self._etiqueta_criterio.configure(text="")
        self._dibujar_grafica_vacia()
        self._lienzo.draw()

    def _actualizar_etiqueta_ranuras(self) -> None:
        partes = []
        for clave in ("A", "B"):
            guardado = self._ranuras[clave]
            if guardado is None:
                partes.append(f"{clave}: vacía")
            else:
                seleccion, resultado = guardado
                filas, columnas = seleccion.forma
                partes.append(
                    f"{clave}: {filas}×{columnas}, "
                    f"{float(resultado['energia_total_kwh']):g} kWh"
                )
        self._etiqueta_ranuras.configure(text="    ".join(partes))

    def _dibujar_grafica_vacia(self) -> None:
        self._ejes.clear()
        self._ejes.set_title("Potencia total por intervalo")
        self._ejes.set_xlabel("Intervalo")
        self._ejes.set_ylabel("Potencia total (W)")
        self._ejes.text(
            0.5,
            0.5,
            "Ejecute el núcleo para ver la gráfica",
            ha="center",
            va="center",
            transform=self._ejes.transAxes,
            color="#888888",
        )
        self._figura.tight_layout()

    def _dibujar_grafica(self, seleccion: Seleccion, resultado: dict) -> None:
        """Dibuja P_i usando **el arreglo que devolvió el núcleo C++**."""
        potencias = [float(v) for v in resultado["potencia_total_por_intervalo_w"]]
        etiquetas = [str(i) for i in seleccion.indices_filas]

        self._ejes.clear()
        posiciones = range(len(potencias))
        barras = self._ejes.bar(posiciones, potencias, color="#2f6fa8")

        self._ejes.set_title(
            "Potencia total por intervalo (suma de los equipos seleccionados)"
        )
        self._ejes.set_xlabel("Índice del intervalo en la tabla original")
        self._ejes.set_ylabel("Potencia total (W)")
        self._ejes.set_xticks(list(posiciones))
        self._ejes.set_xticklabels(etiquetas)
        self._ejes.grid(axis="y", linestyle=":", alpha=0.6)

        # Etiqueta encima de cada barra: con pocos intervalos ayuda a leer la
        # gráfica y a confrontarla con la tabla.
        if len(potencias) <= 16:
            for barra, valor in zip(barras, potencias):
                self._ejes.annotate(
                    f"{valor:g}",
                    xy=(barra.get_x() + barra.get_width() / 2, valor),
                    xytext=(0, 3),
                    textcoords="offset points",
                    ha="center",
                    fontsize=8,
                )

        self._figura.tight_layout()
        self._lienzo.draw()

    # ==================================================================
    # Utilidades
    # ==================================================================

    @staticmethod
    def _poner_texto(campo: ttk.Entry, texto: str) -> None:
        campo.delete(0, tk.END)
        campo.insert(0, texto)

    def _informar(self, mensaje: str) -> None:
        self._barra_estado.configure(text=mensaje)

    def _reportar_error(self, titulo: str, error: Exception) -> None:
        """Muestra el error en un diálogo y en la barra de estado.

        La interfaz nunca se cae por un dato malo: todo problema esperable llega
        aquí convertido en un mensaje.
        """
        mensaje = str(error)
        messagebox.showerror(titulo, mensaje)
        self._informar(f"{titulo}: {mensaje.splitlines()[0]}")


class VentanaComparacion(tk.Toplevel):
    """Ventana que enfrenta dos selecciones ya calculadas por el núcleo."""

    def __init__(self, padre: tk.Misc, ranura_a, ranura_b) -> None:
        super().__init__(padre)
        self.title("Comparación de selecciones A vs B")
        self.geometry("860x420")
        self.transient(padre)

        seleccion_a, resultado_a = ranura_a
        seleccion_b, resultado_b = ranura_b

        tabla = ttk.Treeview(
            self,
            columns=("concepto", "a", "b", "diferencia"),
            show="headings",
            height=10,
        )
        for clave, titulo, ancho, alineacion in (
            ("concepto", "Concepto", 230, "w"),
            ("a", "Selección A", 210, "w"),
            ("b", "Selección B", 210, "w"),
            ("diferencia", "Diferencia (B − A)", 170, "w"),
        ):
            tabla.heading(clave, text=titulo)
            tabla.column(clave, width=ancho, anchor=alineacion)
        tabla.pack(fill="both", expand=True, padx=8, pady=8)

        energia_a = float(resultado_a["energia_total_kwh"])
        energia_b = float(resultado_b["energia_total_kwh"])
        costo_a = float(resultado_a["costo_total_cop"])
        costo_b = float(resultado_b["costo_total_cop"])

        filas = [
            ("Criterio de selección", seleccion_a.descripcion, seleccion_b.descripcion, ""),
            (
                "Intervalos (filas)",
                f"{len(seleccion_a.indices_filas)} → {seleccion_a.indices_filas}",
                f"{len(seleccion_b.indices_filas)} → {seleccion_b.indices_filas}",
                f"{len(seleccion_b.indices_filas) - len(seleccion_a.indices_filas):+d}",
            ),
            (
                "Equipos (columnas)",
                f"{len(seleccion_a.nombres_equipos)} → "
                f"{', '.join(seleccion_a.nombres_equipos)}",
                f"{len(seleccion_b.nombres_equipos)} → "
                f"{', '.join(seleccion_b.nombres_equipos)}",
                f"{len(seleccion_b.indices_columnas) - len(seleccion_a.indices_columnas):+d}",
            ),
            (
                "Energía total (kWh)",
                f"{energia_a:g}",
                f"{energia_b:g}",
                self._diferencia(energia_a, energia_b, "{:+g}"),
            ),
            (
                "Costo total (COP)",
                f"{costo_a:,.2f}",
                f"{costo_b:,.2f}",
                self._diferencia(costo_a, costo_b, "{:+,.2f}"),
            ),
        ]
        for fila in filas:
            tabla.insert("", "end", values=fila)

        ttk.Label(
            self,
            text="Ambas columnas provienen de ejecuciones independientes del núcleo "
            "C++; Python solo resta los totales para mostrar la diferencia.",
            foreground="#555555",
            wraplength=820,
        ).pack(anchor="w", padx=10, pady=(0, 6))

        ttk.Button(self, text="Cerrar", command=self.destroy).pack(pady=(0, 10))

    @staticmethod
    def _diferencia(valor_a: float, valor_b: float, formato: str = "{:+g}") -> str:
        """Diferencia absoluta y relativa, con el formato propio de la magnitud.

        El formato llega como parámetro porque los kWh se leen mejor en notación
        corta ("+0.55") y los pesos en notación fija con dos decimales
        ("+440.00"); un único formato dejaría uno de los dos ilegible.
        """
        delta = valor_b - valor_a
        texto = formato.format(delta)
        if valor_a == 0:
            return texto
        porcentaje = delta / valor_a * 100.0
        return f"{texto}  ({porcentaje:+.1f} %)"
