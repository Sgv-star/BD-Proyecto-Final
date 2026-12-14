"""Bloques de horario semanal de los médicos (historia 22)."""

import streamlit as st

from app import auth
from app.data import repo
from app.ui.layout import datos_pendientes

d = datos_pendientes(repo)
from app.ui import components as c
from app.ui.layout import aviso_sin_datos, guard

aviso_sin_datos()
guard("Administrador")

c.page_header("Horarios de médicos", "Defina los bloques semanales de disponibilidad", "Administración")

DIAS = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb"]

col_lista, col_form = st.columns([1.15, 1], gap="large")

with col_lista, st.container(border=True):
    medicos = d._medicos()
    medico = st.selectbox("Médico", [m["nombre"] for m in medicos])
    m = next(x for x in medicos if x["nombre"] == medico)
    st.markdown(f'<div class="sv-soft">{c.esc(m["especialidad"])} · Consultorio {c.esc(m["consultorio"])}</div>',
                unsafe_allow_html=True)
    st.write("")
    c.section("Bloques vigentes")
    bloques_activos = [h for h in d.horarios() if h["medico_id"] == m["id"] and h["activo"]]
    filas = [c.row(
        h["dia"].capitalize(),
        f"{h['dia'].capitalize()} · {h['desde']} – {h['hasta']}",
        f"Bloque #{h['bloque']} · {h['horas']} h",
        c.pills([(h["dia"].capitalize(), "info")]),
    ) for h in bloques_activos]
    c.rows(filas)

    if bloques_activos:
        st.write("")
        c.section("Eliminar bloque")
        opciones = {
            f"Bloque #{h['bloque']} · {h['dia'].capitalize()} {h['desde']}–{h['hasta']}": h["id"]
            for h in bloques_activos
        }
        sel_label = st.selectbox("Seleccione el bloque a eliminar", list(opciones))
        sel_id = opciones[sel_label]

        if st.button("Eliminar bloque seleccionado", use_container_width=True):
            afectadas = d.citas_en_bloque(sel_id)
            if not afectadas:
                d.eliminar_bloque(sel_id)
                st.session_state.pop("bloque_pendiente_eliminar", None)
                st.success(f"{sel_label} eliminado.")
                st.rerun()
            else:
                st.session_state["bloque_pendiente_eliminar"] = (sel_id, sel_label, afectadas)

        pendiente = st.session_state.get("bloque_pendiente_eliminar")
        if pendiente and pendiente[0] == sel_id:
            _, lbl, afectadas = pendiente
            detalle = "\n".join(
                f"- {d.fecha_es(ci['fecha'])} {ci['hora']} · {ci['paciente']}"
                for ci in afectadas
            )
            st.warning(
                f"Este bloque tiene **{len(afectadas)} cita(s) programada(s)** afectada(s):\n\n{detalle}"
            )
            b1, b2 = st.columns(2)
            if b1.button("Confirmar eliminación", type="primary", use_container_width=True):
                d.eliminar_bloque(sel_id)
                st.session_state.pop("bloque_pendiente_eliminar", None)
                st.success(f"{lbl} eliminado tras confirmación.")
                st.rerun()
            if b2.button("Cancelar", use_container_width=True):
                st.session_state.pop("bloque_pendiente_eliminar", None)
                st.rerun()

with col_form, st.container(border=True):
    c.section("Agregar bloque")
    with st.form("bloque", border=False):
        dia = st.selectbox("Día de la semana", DIAS)
        h1, h2 = st.columns(2)
        inicio = h1.time_input("Hora de inicio", value=d.time(7, 0))
        fin = h2.time_input("Hora de fin", value=d.time(12, 0))
        if st.form_submit_button("Guardar bloque", type="primary", use_container_width=True):
            if inicio >= fin:
                st.error("La hora de inicio debe ser anterior a la hora de fin.")
            else:
                try:
                    m = next(x for x in d._medicos() if x["nombre"] == medico)
                    nro = len(m["bloques"]) + 1
                    d.agregar_bloque(m["id"], nro, dia, inicio, fin)
                    st.success(f"Bloque {dia} {inicio:%H:%M}–{fin:%H:%M} guardado.")
                except ValueError as exc:
                    st.error(str(exc))
    c.note("Si el bloque se solapa con otro del mismo médico, o se elimina uno con citas "
           "programadas, el sistema lo rechaza o avisa de las citas afectadas.")
