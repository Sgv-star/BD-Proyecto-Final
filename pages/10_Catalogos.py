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
                if not nombre.strip():
                    st.error("El nombre es obligatorio.")
                elif any(nombre.strip().lower() == x["nombre"].lower() for x in d.especialidades()):
                    st.error("Ya existe una especialidad con ese nombre.")
                else:
                    try:
                        d.crear_especialidad(nombre.strip(), desc.strip())
                        st.success("Especialidad creada.")
                    except ValueError as exc:
                        st.error(str(exc))
        c.note("Una especialidad con médicos asociados solo puede desactivarse, no eliminarse.")

    especialidades = d.especialidades()
    if especialidades:
        st.write("")
        esp_edit = st.selectbox("Especialidad para editar", especialidades,
                                format_func=lambda e: e["nombre"], key="esp_edit")
        with st.form("editar_especialidad", border=False):
            nombre_edit = st.text_input("Nombre", value=esp_edit["nombre"])
            desc_edit = st.text_area("Descripción", value=esp_edit["descripcion"])
            estado_edit = st.selectbox("Estado", ["activo", "inactivo"],
                                       index=0 if esp_edit["activa"] else 1)
            if st.form_submit_button("Guardar cambios"):
                duplicada = any(e["id"] != esp_edit["id"] and e["nombre"].lower() == nombre_edit.strip().lower()
                                for e in d.especialidades())
                if duplicada:
                    st.error("Ya existe una especialidad con ese nombre.")
                else:
                    try:
                        d.actualizar_especialidad(esp_edit["id"], nombre_edit, desc_edit, estado_edit)
                        st.success("Especialidad actualizada.")
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))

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
            razon_s = g[0].text_input("Razón social")
            nit_s = g[1].text_input("NIT")
            cobertura_s = g[2].number_input("Cobertura %", 0, 100, 80)
            telefono_s = st.text_input("Teléfono de contacto")
            copago_s = st.number_input("Valor de copago", min_value=0, step=1000, value=15000)
            if st.form_submit_button("Agregar aseguradora", type="primary", use_container_width=True):
                if not razon_s.strip() or not nit_s.strip():
                    st.error("Razón social y NIT son obligatorios.")
                else:
                    try:
                        d.crear_aseguradora(
                            nit=nit_s.strip(),
                            razon_social=razon_s.strip(),
                            cobertura=float(cobertura_s),
                            copago=float(copago_s),
                            telefono=telefono_s.strip() or None,
                        )
                        st.success("Aseguradora agregada.")
                    except ValueError as exc:
                        st.error(str(exc))

        aseguradoras = d.aseguradoras()
        if aseguradoras:
            aseg_edit = st.selectbox("Aseguradora para editar", aseguradoras,
                                     format_func=lambda a: a["razon_social"], key="aseg_edit")
            with st.form("editar_aseguradora", border=False):
                a1, a2 = st.columns(2)
                nit_edit = a1.text_input("NIT", value=aseg_edit["nit"])
                razon_edit = a2.text_input("Razón social", value=aseg_edit["razon_social"])
                a3, a4 = st.columns(2)
                cobertura_edit = a3.number_input("Cobertura %", min_value=0, max_value=100,
                                                 value=aseg_edit["cobertura"])
                copago_edit = a4.number_input("Copago", min_value=0, value=aseg_edit["copago"], step=1000)
                tel_edit = st.text_input("Teléfonos (separados por coma)",
                                         value=", ".join(aseg_edit["telefonos"]))
                estado_edit = st.selectbox("Estado", ["activo", "inactivo"],
                                           index=0 if aseg_edit["activa"] else 1)
                if st.form_submit_button("Guardar cambios"):
                    duplicada = any(a["id"] != aseg_edit["id"] and a["nit"] == nit_edit.strip()
                                    for a in d.aseguradoras())
                    if duplicada:
                        st.error("Ya existe una aseguradora con ese NIT.")
                    else:
                        try:
                            d.actualizar_aseguradora(
                                aseg_edit["id"], nit_edit, razon_edit, float(cobertura_edit),
                                float(copago_edit), estado_edit,
                                [t.strip() for t in tel_edit.split(",") if t.strip()],
                            )
                            st.success("Aseguradora actualizada.")
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))

with tab_medios:
    with st.container(border=True):
        c.section("Medios de pago")
        st.markdown(" ".join(c.pills([(m["nombre"], "ok" if m["activo"] else "muted")]) for m in d.medios_pago()),
                    unsafe_allow_html=True)
        st.write("")
        g = st.columns([2, 1])
        medio_nombre = g[0].text_input("Nuevo medio de pago", placeholder="Ej. Daviplata")
        g[1].write("")
        if g[1].button("Agregar", type="primary", use_container_width=True):
            if not medio_nombre.strip():
                st.error("El nombre es obligatorio.")
            else:
                try:
                    d.crear_medio_pago(medio_nombre.strip())
                    st.success("Medio de pago agregado al catálogo.")
                except ValueError as exc:
                    st.error(str(exc))
