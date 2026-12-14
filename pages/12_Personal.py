"""Registrar personal, supervisión y especialidades (historia 21)."""

import streamlit as st

from app import auth
from app.data import repo
from app.ui.layout import datos_pendientes

d = datos_pendientes(repo)
from app.ui import components as c
from app.ui.layout import aviso_sin_datos, guard

aviso_sin_datos()
guard("Administrador")

c.page_header("Personal del centro", "Médicos y administrativos, supervisión y especialidades", "Administración")


def antiguedad(fecha) -> str:
    años = d.HOY.year - fecha.year - ((d.HOY.month, d.HOY.day) < (fecha.month, fecha.day))
    return f"{max(años, 0)} años"


tab_lista, tab_nuevo = st.tabs(["Directorio", "Registrar empleado"])

with tab_lista:
    with st.container(border=True):
        filas = []
        for p in d.personal():
            badge = c.pills([(p["tipo"], "info")])
            filas.append(c.row(
                c.avatar_initials(p["nombre"]), p["nombre"],
                f"{p['cargo']} · ingreso {d.fecha_es(p['ingreso'])} ({antiguedad(p['ingreso'])}) · "
                f"supervisor: {p['supervisor']}",
                badge,
            ))
        c.rows(filas)

with tab_nuevo:
    with st.container(border=True):
        c.section("Nuevo empleado")
        tipo = st.selectbox("Tipo de empleado", ["Médico", "Administrativo"])
        try:
            esp_activas = [e["nombre"] for e in repo.especialidades() if e["activa"]]
        except NotImplementedError:
            esp_activas = []
        with st.form("empleado", border=False):
            g = st.columns(2)
            tipo_doc = g[0].selectbox("Tipo de documento", ["CC", "CE", "PA"])
            doc = g[1].text_input("Número de documento")
            nombre = st.text_input("Nombre completo")
            h = st.columns(2)
            ingreso = h[0].date_input("Fecha de ingreso", value=d.HOY)
            supervisor = h[1].selectbox("Supervisor", ["—"] + [x["nombre"] for x in d.personal()])

            if tipo == "Médico":
                st.markdown('<div class="sv-eyebrow" style="margin-top:.6rem">Datos médicos</div>',
                            unsafe_allow_html=True)
                m1, m2, m3 = st.columns(3)
                registro_medico = m1.text_input("Registro médico")
                consultorio = m2.text_input("Consultorio")
                especialidades_sel = m3.multiselect("Especialidades", [e["nombre"] for e in d.especialidades() if e["activa"]])
                cargo = None
                nivel_acc = None
                username = None
                password = None
            else:
                st.markdown('<div class="sv-eyebrow" style="margin-top:.6rem">Acceso</div>',
                            unsafe_allow_html=True)
                a1, a2 = st.columns(2)
                cargo = a1.text_input("Cargo")
                nivel_acc_map = {
                    "Recepcionista": "recepcionista",
                    "Administrador": "administrador",
                    "Dirección": "direccion",
                }
                nivel_acc = nivel_acc_map[a2.selectbox("Rol / Nivel de acceso", list(nivel_acc_map))]
                registro_medico = None
                consultorio = None
                especialidades_sel = []
                username = st.text_input("Usuario de sistema", placeholder="usuario de ingreso")
                password = st.text_input("Contraseña", type="password")
            if st.form_submit_button("Guardar empleado", type="primary", use_container_width=True):
                if not doc or not nombre:
                    st.error("Documento y nombre son obligatorios.")
                elif supervisor == nombre:
                    st.error("Un empleado no puede ser su propio supervisor.")
                elif tipo == "Médico" and (not registro_medico or not consultorio):
                    st.error("Registro médico y consultorio son obligatorios para el médico.")
                elif tipo == "Administrativo" and (not cargo or not username or not password):
                    st.error("Cargo, usuario y contraseña son obligatorios para el administrativo.")
                else:
                    try:
                        d.registrar_empleado(
                            tipo_documento=tipo_doc,
                            numero_documento=doc,
                            nombre=nombre,
                            fecha_ingreso=ingreso,
                            tipo_empleado=tipo,
                            supervisor_nombre=supervisor if supervisor != "—" else None,
                            registro_medico=registro_medico,
                            consultorio=consultorio,
                            especialidades=especialidades_sel,
                            cargo=cargo,
                            nivel_acceso=nivel_acc,
                            username=username,
                            password=password,
                        )
                        st.success("Empleado registrado. La antigüedad se calcula desde la fecha de ingreso.")
                    except ValueError as exc:
                        st.error(str(exc))
