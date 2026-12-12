"""Punto de entrada único del Centro Médico Salud Vital.

`st.navigation` cambia la lista de páginas según la sesión:

- Sin sesión: solo la pantalla de inicio de sesión.
- Con sesión: únicamente las pantallas del rol (menú lateral propio).

Todo se dibuja desde la función de cada `st.Page`, así que al iniciar o cerrar
sesión basta con cambiar el estado y volver a ejecutar la app.
"""

import runpy

import streamlit as st

from app import auth
from app.data import db
from app.data import repo  # noqa: F401  (capa de datos, mismo import que las pantallas)
from app.routes import PAGES, url_path
from app.ui import components as c
from app.ui.layout import sidebar
from app.ui.styles import CSS

st.set_page_config(page_title="Salud Vital", page_icon="✚", layout="wide",
                   initial_sidebar_state="expanded")
st.markdown(CSS, unsafe_allow_html=True)
auth.init()


# ---------------------------------------------------------------- Pantallas
def login() -> None:
    """Pantalla de inicio de sesión."""
    st.session_state.pop("cerrar_sesion", None)
    if st.session_state.pop("sesion_cerrada", False):
        st.success("Sesión cerrada correctamente.", icon=":material/check_circle:")

    left, right = st.columns([1.05, 1], gap="large")
    with left:
        hero = f"""
        <div class="sv-login-hero">
          {c.logo(text_color="#FFFFFF", subtitle="Centro Médico · Tuluá")}
          <h2>Tu salud,<br/>en las mejores manos.</h2>
          <p>Plataforma de gestión clínica para agendar citas, atender pacientes y
          administrar la operación del centro.</p>
          <ul>
            <li>Agenda médica en tiempo real</li>
            <li>Atención con y sin cita previa</li>
            <li>Facturación, convenios y cartera</li>
            <li>Informes de gestión para la dirección</li>
          </ul>
        </div>"""
        st.markdown(hero, unsafe_allow_html=True)
        st.markdown(
            '<div class="sv-card" style="margin-top:1rem">'
            '<div class="sv-pill is-ok">Atención telefónica 24/7 · (602) 234 5500</div>'
            '<div style="margin-top:.6rem;font-size:.9rem;color:#5F7480">'
            'Calle 25 # 12-40, Tuluá · Valle del Cauca</div></div>',
            unsafe_allow_html=True,
        )

    with right:
        st.markdown('<div style="height:.4rem"></div>', unsafe_allow_html=True)
        st.markdown('<div class="sv-eyebrow">Bienvenido</div><h1 style="margin-top:0">Iniciar sesión</h1>',
                    unsafe_allow_html=True)
        st.caption("Ingrese con el usuario asignado por la administración del centro.")
        with st.form("login", border=False):
            usuario = st.text_input("Usuario", placeholder="usuario")
            clave = st.text_input("Contraseña", type="password", placeholder="••••••••")
            enviar = st.form_submit_button("Entrar", type="primary", use_container_width=True)
        if enviar:
            if not usuario.strip() or not clave:
                st.error("Escriba su usuario y contraseña.")
            else:
                ok, msg = auth.login(usuario, clave)
                if ok:
                    st.rerun()
                else:
                    st.error(msg)
        if not db.estado()[0]:
            st.caption("Sin conexión a la base de datos: el inicio de sesión no está "
                       "disponible. Inicie PostgreSQL y revise el archivo `.env`.")


def pantalla(archivo: str) -> None:
    """Contenido de una pantalla interna (la barra lateral la dibuja el entrypoint)."""
    runpy.run_path(archivo, run_name="__page__")


# ---------------------------------------------------------------- Navegación
u = auth.actual()
if u is None:
    paginas = [st.Page(login, title="Iniciar sesión", url_path="iniciar-sesion", default=True)]
else:
    paginas = [
        st.Page(lambda a=archivo: pantalla(a), title=titulo, icon=icono,
                url_path=url_path(archivo), default=(i == 0))
        for i, (titulo, archivo, icono) in enumerate(PAGES[u["rol"]])
    ]
    sidebar(u, paginas)

st.navigation(paginas, position="hidden").run()
