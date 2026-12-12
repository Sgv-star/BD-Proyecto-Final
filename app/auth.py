"""Sesion de usuario y control de acceso por rol.

Los roles definen el menu automaticamente (historia 23, criterio 2): cada
usuario solo ve las opciones de su perfil (ver `app.routes.PAGES`).

La autenticacion se resuelve contra la base de datos: la tabla de usuarios y el
calculo del hash de la contraseña se implementan en `app/data/repo.py`
(funciones `autenticar()` y `usuarios()`).
"""

from __future__ import annotations

import streamlit as st

from app.data import repo


def init() -> None:
    st.session_state.setdefault("usuario", None)


def login(usuario: str, clave: str) -> tuple[bool, str]:
    """Valida las credenciales contra la BD y abre la sesion."""
    try:
        ok, msg, datos = repo.autenticar(usuario.strip(), clave)
    except NotImplementedError:
        return False, ("La consulta de inicio de sesión aún no está implementada. "
                       "Escriba el SQL de `autenticar()` en `app/data/repo.py`.")
    if ok and datos:
        st.session_state["usuario"] = datos
    return ok, msg


def logout() -> None:
    st.session_state["usuario"] = None


def actual() -> dict | None:
    return st.session_state.get("usuario")
