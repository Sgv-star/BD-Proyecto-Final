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


tab_lista, tab_nuevo, tab_editar = st.tabs(["Directorio", "Registrar empleado", "Editar / retirar"])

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
                especialidades_sel = m3.multiselect("Especialidades", esp_activas)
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

with tab_editar:
    personas = d.personal()
    if not personas:
        st.info("No hay empleados para editar.")
    else:
        seleccionado = st.selectbox("Empleado", personas,
                                    format_func=lambda p: f"{p['nombre']} · {p['documento']}",
                                    key="empleado_editar")
        supervisores = [p for p in personas if p["id"] != seleccionado["id"]]
        supervisor_opciones = [None] + supervisores
        supervisor_idx = next((i for i, p in enumerate(supervisor_opciones)
                               if p and p["id"] == seleccionado["supervisor_id"]), 0)
        with st.form("editar_empleado", border=False):
            g = st.columns(2)
            tipos_doc = ["CC", "CE", "PA"]
            tipo_doc = g[0].selectbox("Tipo de documento", tipos_doc,
                                      index=tipos_doc.index(seleccionado["tipo_doc"]))
            documento = g[1].text_input("Número de documento", value=seleccionado["numero_documento"])
            nombre = st.text_input("Nombre completo", value=seleccionado["nombre"])
            g2 = st.columns(2)
            correo = g2[0].text_input("Correo", value=seleccionado["correo"])
            ingreso = g2[1].date_input("Fecha de ingreso", value=seleccionado["ingreso"])
            supervisor = st.selectbox(
                "Supervisor", supervisor_opciones,
                format_func=lambda p: "Sin supervisor" if p is None else p["nombre"],
                index=supervisor_idx,
            )
            telefonos = st.text_input("Teléfonos (separados por coma)",
                                      value=", ".join(seleccionado["telefonos"]))
            if seleccionado["tipo"] == "Médico":
                registro = st.text_input("Registro médico", value=seleccionado["registro_medico"])
                consultorio = st.text_input("Consultorio", value=seleccionado["consultorio"])
                mapa_especialidades = {e["nombre"]: e["id"] for e in d.especialidades()}
                actuales = [x.strip() for x in seleccionado["especialidades"].split(",") if x.strip()]
                esp_sel = st.multiselect("Especialidades", list(mapa_especialidades), default=actuales)
                subtipo = {"registro_medico": registro, "consultorio": consultorio}
                esp_ids = [mapa_especialidades[x] for x in esp_sel]
            else:
                nivel_map = {"Recepcionista": "recepcionista", "Administrador": "administrador", "Dirección": "direccion"}
                roles = list(nivel_map)
                rol_actual = seleccionado["nivel"] if seleccionado["nivel"] in roles else roles[0]
                cargo = st.text_input("Cargo", value=seleccionado["cargo"])
                rol = st.selectbox("Rol", roles, index=roles.index(rol_actual))
                subtipo = {"cargo": cargo, "nivel_acceso": nivel_map[rol]}
                esp_ids = []

            if st.form_submit_button("Guardar cambios", type="primary", use_container_width=True):
                duplicado = any(
                    p["id"] != seleccionado["id"] and p["tipo_doc"] == tipo_doc
                    and p["numero_documento"] == documento.strip()
                    for p in d.personal()
                )
                if duplicado:
                    st.error("Ya existe un empleado con ese documento.")
                else:
                    try:
                        d.actualizar_personal(
                            seleccionado["id"],
                            {"tipo_documento": tipo_doc, "numero_documento": documento, "nombre": nombre,
                             "correo": correo, "fecha_ingreso": ingreso,
                             "id_supervisor": supervisor["id"] if supervisor else None},
                            subtipo,
                            [t.strip() for t in telefonos.split(",") if t.strip()],
                            esp_ids,
                        )
                        st.success("Empleado actualizado.")
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))

        with st.form("estado_empleado", border=False):
            estados = ["activo", "inactivo", "retirado"]
            estado = st.selectbox("Estado laboral", estados,
                                  index=estados.index(seleccionado["estado_laboral"]))
            if st.form_submit_button("Guardar estado"):
                try:
                    d.cambiar_estado_personal(seleccionado["id"], estado)
                    st.success("Estado laboral actualizado.")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
