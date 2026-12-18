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
    cuentas = d.usuarios()
    con_cuenta = {u["nombre"] for u in cuentas}
    admins_sin_cuenta = [
        p for p in d.personal()
        if p["tipo"] == "Administrativo" and p["nombre"] not in con_cuenta
    ]

    if not admins_sin_cuenta:
        st.info("Todos los empleados administrativos ya tienen cuenta asignada.")
    else:
        with st.form("usuario", border=False):
            empleado = st.selectbox("Empleado administrativo", [p["nombre"] for p in admins_sin_cuenta])
            usuario = st.text_input("Usuario", placeholder="usuario de ingreso")
            clave = st.text_input("Contraseña", type="password", placeholder="Contraseña inicial")
            rol = st.selectbox("Rol", list(PAGES))
            if st.form_submit_button("Crear usuario", type="primary", use_container_width=True):
                if not usuario.strip() or not clave:
                    st.error("Usuario y contraseña son obligatorios.")
                else:
                    try:
                        emp = next(p for p in admins_sin_cuenta if p["nombre"] == empleado)
                        d.crear_usuario(emp["id"], usuario.strip(), clave, rol)
                        st.success(f"Usuario «{usuario.strip()}» creado con rol {rol}. La contraseña se almacena cifrada.")
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))

    st.write("")
    c.section("Activar o desactivar acceso")
    u_actual = auth.actual()
    if cuentas:
        opciones_u = {
            f"@{u['usuario']} · {u['nombre']} ({'Activo' if u['activo'] else 'Inactivo'})": u
            for u in cuentas
        }
        sel_u = opciones_u[st.selectbox("Cuenta", list(opciones_u))]
        nuevo_estado = not sel_u["activo"]
        texto_btn = "Activar usuario" if nuevo_estado else "Desactivar usuario"
        if st.button(texto_btn, use_container_width=True):
            if u_actual and sel_u["id"] == u_actual["id"] and not nuevo_estado:
                st.error("No puede desactivar su propia cuenta mientras tiene sesión abierta.")
            else:
                try:
                    d.cambiar_estado_usuario(sel_u["id"], nuevo_estado)
                    st.success(f"Usuario @{sel_u['usuario']} {'activado' if nuevo_estado else 'desactivado'}.")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
    c.note("Al desactivar un usuario, su acceso queda denegado aunque conozca la contraseña.")