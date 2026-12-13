"""Usuarios y roles de acceso (historia 23)."""

import streamlit as st

from app import auth
from app.data import repo
from app.ui.layout import datos_pendientes

d = datos_pendientes(repo)
from app.routes import PAGES
from app.ui import components as c
from app.ui.layout import aviso_sin_datos, guard

aviso_sin_datos()
guard("Administrador")

c.page_header("Usuarios y roles", "Control de acceso por perfil: recepción, administración y dirección", "Administración")

col_lista, col_form = st.columns([1.2, 1], gap="large")

with col_lista, st.container(border=True):
    c.section("Usuarios del sistema", f"{len(d.usuarios())} cuentas")
    filas = []
    for u in d.usuarios():
        filas.append(c.row(
            c.avatar_initials(u["nombre"]), u["nombre"],
            f"@{u['usuario']}",
            c.pills([(u["rol"], "info")]) + " " + c.pills([("Activo" if u["activo"] else "Inactivo",
                                                           "ok" if u["activo"] else "muted")]),
        ))
    c.rows(filas)

    st.write("")
    c.section("Qué ve cada rol")
    for rol, opciones in PAGES.items():
        titulos = " · ".join(titulo for titulo, _ruta, _icono in opciones)
        st.markdown(f'<div style="margin:.35rem 0"><b>{c.esc(rol)}:</b> '
                    f'<span class="sv-soft">{c.esc(titulos)}</span></div>',
                    unsafe_allow_html=True)

with col_form, st.container(border=True):
    c.section("Crear usuario")
    with st.form("usuario", border=False):
        empleado = st.selectbox("Empleado", [p["nombre"] for p in d.personal()])
        usuario = st.text_input("Usuario", placeholder="usuario de ingreso")
        clave = st.text_input("Contraseña", type="password", value="••••••••")
        rol = st.selectbox("Rol", list(PAGES))
        if st.form_submit_button("Crear usuario", type="primary", use_container_width=True):
            if not usuario.strip():
                st.error("El usuario es obligatorio.")
            else:
                try:
                    emp = next(p for p in d.personal() if p["nombre"] == empleado)
                    d.crear_usuario(emp["id"], usuario.strip(), clave, rol)
                    st.success(f"Usuario «{usuario}» creado con rol {rol}. La contraseña se almacena cifrada.")
                except ValueError as exc:
                    st.error(str(exc))
    c.note("Al desactivar un usuario, su acceso queda denegado aunque conozca la contraseña.")
