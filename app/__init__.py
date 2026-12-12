"""Centro Medico Salud Vital - frontend (Streamlit sin ORM)."""

import sys

# La consola de Windows suele usar cp1252 y rompe con los acentos del dominio.
# Forzar UTF-8 en texto y en la salida (afecta tambien al driver de BD mas adelante).
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")
