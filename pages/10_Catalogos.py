"""Catálogos: especialidades, aseguradoras, convenios y medios de pago (historias 18 y 19)."""

import streamlit as st

from app import auth
from app.data import repo
from app.ui.layout import datos_pendientes

d = datos_pendientes(repo)
from app.ui import components as c
from app.ui.layout import aviso_sin_datos, guard

aviso_sin_datos()
guard("Administrador")

c.page_header("Catálogos maestros", "Especialidades, aseguradoras, convenios y medios de pago", "Administración")

tab_esp, tab_aseg, tab_medios = st.tabs(["Especialidades", "Aseguradoras", "Medios de pago"])

with tab_esp:
    col_lista, col_nuevo = st.columns([1.2, 1], gap="large")
    with col_lista, st.container(border=True):
        c.section("Especialidades", f"{len(d.especialidades())} registros")
        filas = []
        for e in d.especialidades():
            filas.append(c.row(
                e["nombre"][:2].upper(), e["nombre"], f"{e['descripcion']} · {e['medicos']} médicos",
                c.state_pill("Activa" if e["activa"] else "Inactiva"),
            ))
        c.rows(filas)
    with col_nuevo, st.container(border=True):
        c.section("Nueva especialidad")
        with st.form("nueva_esp", border=False):
            nombre = st.text_input("Nombre", placeholder="Debe ser único")
            desc = st.text_input("Descripción")
            if st.form_submit_button("Crear especialidad", type="primary", use_container_width=True):
                if any(nombre.strip().lower() == x["nombre"].lower() for x in d.especialidades()):
                    st.error("Ya existe una especialidad con ese nombre.")
                else:
                    st.success("Especialidad creada.")
        c.note("Una especialidad con médicos asociados solo puede desactivarse, no eliminarse.")

with tab_aseg:
    with st.container(border=True):
        c.section("Aseguradoras", "NIT único")
        filas = []
        for a in d.aseguradoras():
            filas.append(c.row(
                a["razon_social"][:2].upper(), a["razon_social"],
                f"NIT {a['nit']} · {a['telefono']}",
                c.pills([(f"Cobertura {a['cobertura']}%", "ok")]),
            ))
        c.rows(filas)
        st.write("")
        with st.form("aseg", border=False):
            g = st.columns(3)
            g[0].text_input("Razón social")
            g[1].text_input("NIT")
            g[2].number_input("Cobertura %", 0, 100, 80)
            st.text_input("Teléfono de contacto")
            if st.form_submit_button("Agregar aseguradora", type="primary", use_container_width=True):
                st.success("Aseguradora agregada.")

with tab_medios:
    with st.container(border=True):
        c.section("Medios de pago")
        st.markdown(" ".join(c.pills([(m["nombre"], "ok" if m["activo"] else "muted")]) for m in d.medios_pago()),
                    unsafe_allow_html=True)
        st.write("")
        g = st.columns([2, 1])
        g[0].text_input("Nuevo medio de pago", placeholder="Ej. Daviplata")
        g[1].write("")
        if g[1].button("Agregar", type="primary", use_container_width=True):
            st.success("Medio de pago agregado al catálogo.")
