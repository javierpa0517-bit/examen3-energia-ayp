"""Punto de entrada de la aplicación.

Uso:
    python app/main.py

Mantener el arranque en un archivo aparte deja la clase ``App`` libre de
decisiones de entorno (rutas, codificación, comprobaciones previas) y permite
importar la interfaz desde las pruebas sin abrir ninguna ventana.
"""

from __future__ import annotations

import sys
from pathlib import Path

# La carpeta de la aplicación debe estar en la ruta de búsqueda de módulos para
# que funcionen los imports entre los archivos de app/ aunque se lance el
# programa desde otra carpeta (por ejemplo, "python app/main.py" desde la raíz).
CARPETA_APP = Path(__file__).resolve().parent
if str(CARPETA_APP) not in sys.path:
    sys.path.insert(0, str(CARPETA_APP))

from interfaz import App  # noqa: E402


def main() -> int:
    aplicacion = App()
    aplicacion.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
