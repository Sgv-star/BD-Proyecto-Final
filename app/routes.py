"""Definicion central de pantallas por rol.

Se usa tanto para el menu de la barra lateral como para registrar las paginas
con `st.navigation`. La navegacion no depende de la deteccion automatica de la
carpeta `pages/`, que puede fallar al navegar con parametros en la URL.
"""

from __future__ import annotations

LOGIN_PAGE = "Iniciar-sesion"

PAGES = {
    "Recepcionista": [
        ("Agenda", "pages/1_Agenda.py", ":material/calendar_month:"),
        ("Citas", "pages/2_Citas.py", ":material/event_note:"),
        ("Sala de espera", "pages/3_Sala_de_espera.py", ":material/hourglass_top:"),
        ("Pacientes", "pages/4_Pacientes.py", ":material/groups:"),
        ("Costos y tarifas", "pages/5_Costos.py", ":material/payments:"),
        ("Facturación", "pages/6_Facturacion.py", ":material/receipt_long:"),
        ("Deudas", "pages/7_Deudas.py", ":material/account_balance_wallet:"),
    ],
    "Administrador": [
        ("Tarifas", "pages/8_Tarifas.py", ":material/sell:"),
        ("Convenios", "pages/9_Convenios.py", ":material/handshake:"),
        ("Catálogos", "pages/10_Catalogos.py", ":material/category:"),
        ("Servicios", "pages/11_Servicios.py", ":material/biotech:"),
        ("Personal", "pages/12_Personal.py", ":material/badge:"),
        ("Horarios", "pages/13_Horarios.py", ":material/schedule:"),
        ("Usuarios", "pages/14_Usuarios.py", ":material/manage_accounts:"),
    ],
    "Dirección": [
        ("Resumen", "pages/15_Resumen.py", ":material/insights:"),
        ("Informes", "pages/16_Informes.py", ":material/table_chart:"),
        ("Estadísticas", "pages/17_Estadisticas.py", ":material/query_stats:"),
    ],
}


def url_path(archivo: str) -> str:
    """Ruta publica y legible de una pantalla (ej. /Agenda, /Sala-de-espera)."""
    nombre = archivo.rsplit("/", 1)[-1].removesuffix(".py")
    numero, _, titulo = nombre.partition("_")
    if numero.isdigit() and titulo:
        return "/" + titulo.replace("_", "-")
    return "/" + nombre.replace("_", "-")


def first_page(rol: str) -> str:
    nav = PAGES.get(rol, [])
    return nav[0][1] if nav else "streamlit_app.py"
