"""Barra lateral, cierre de sesion y control de acceso por rol."""

from __future__ import annotations

from functools import wraps
from typing import Callable

import streamlit as st

from app import auth
from app.data import db
from app.routes import PAGES
from app.ui import components as c


def sidebar(u: dict, paginas: list) -> None:
    """Dibuja la barra lateral con el menu del rol y el cierre de sesion.

    Todo se ejecuta dentro de la funcion de la pagina (ver `streamlit_app.py`),
    por lo que cambiar el estado y volver a ejecutar basta para navegar.
    """
    if st.session_state.get("cerrar_sesion"):
        auth.logout()
        st.query_params.clear()
        for clave in [k for k in st.session_state if k != "usuario"]:
            del st.session_state[clave]
        st.session_state["sesion_cerrada"] = True
        st.rerun()

    with st.sidebar:
        st.markdown(c.logo(), unsafe_allow_html=True)
        st.markdown(
            '<div class="sv-user">'
            f'<div style="font-weight:800;font-size:.95rem">{c.esc(u["nombre"])}</div>'
            f'<div style="font-size:.78rem;opacity:.85">{c.esc(u["rol"])} · @{c.esc(u["usuario"])}</div>'
            "</div>",
            unsafe_allow_html=True,
        )
        # `st.page_link` solo acepta paginas registradas: se pasan los `st.Page`.
        # Streamlit marca la activa dejando `href=""`; el CSS la resalta.
        for pagina, (titulo, _archivo, _icono) in zip(paginas, PAGES.get(u["rol"], [])):
            st.page_link(pagina, label=titulo)

        st.markdown('<div style="height:14px"></div>', unsafe_allow_html=True)
        if st.button("Cerrar sesión", icon=":material/logout:", use_container_width=True):
            st.session_state["cerrar_sesion"] = True
            st.rerun()

        ok, detalle = db.estado()
        pie = ("Base de datos conectada" if ok else "Sin conexión a la base de datos") + f" · {detalle}"
        st.markdown(
            f'<div style="font-size:.7rem;opacity:.6;margin-top:1rem;line-height:1.4">'
            f'{c.esc(pie)}</div>',
            unsafe_allow_html=True,
        )


def aviso_sin_datos(conectada: bool | None = None) -> None:
    """Aviso mientras la base de datos no responda.

    Se apaga solo cuando la conexion funciona; las pantallas ya consumen `repo`.
    """
    if conectada if conectada is not None else db.estado()[0]:
        return
    st.info(
        "Sin conexión a la base de datos: no se puede consultar la información. "
        "Verifique que el servidor PostgreSQL esté en ejecución y que las credenciales "
        "del archivo `.env` (DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD) sean correctas.",
        icon=":material/database:",
    )


def datos_pendientes(envuelto) -> Callable:
    """Envuelve una función de `repo` para que las pantallas no se rompan.

    Mientras la consulta siga como `NotImplementedError` en `app/data/repo.py`,
    la pantalla muestra un aviso en lugar de una traza. Cuando el equipo escriba
    la consulta, la función deja de mostrar el aviso sin tocar las pantallas.

    Uso en cada pantalla (al principio del archivo):

        d = layout.datos_pendientes(repo)
        ...
        filas = d.citas_hoy()
    """
    class _Pendiente:
        def __getattr__(self, nombre: str) -> Callable:
            funcion = getattr(envuelto, nombre)
            if not callable(funcion):
                return funcion

            @wraps(funcion)
            def envoltura(*args, **kwargs):
                try:
                    return funcion(*args, **kwargs)
                except NotImplementedError as exc:
                    st.info(
                        f"Consulta pendiente de implementar: {exc}. "
                        "Escriba el SQL en `app/data/repo.py` para ver la información.",
                        icon=":material/pending:",
                    )
                    st.stop()

            return envoltura

    return _Pendiente()


def guard(rol: str) -> None:
    """Verifica que el usuario autenticado tenga el rol de la pantalla."""
    u = auth.actual()
    if not u or u["rol"] != rol:
        st.error(f"Esta sección es solo para el perfil {rol}.")
        st.stop()
