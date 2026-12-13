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
    medico = st.selectbox("Médico", [m["nombre"] for m in d._medicos()])
    m = next(x for x in d._medicos() if x["nombre"] == medico)
    st.markdown(f'<div class="sv-soft">{c.esc(m["especialidad"])} · Consultorio {c.esc(m["consultorio"])}</div>',
                unsafe_allow_html=True)
    st.write("")
    c.section("Bloques vigentes")
    filas = [c.row(
        b[0], f"{b[0]} · {b[1]} – {b[2]}", "Bloque semanal",
        c.pills([(f"{b[0]}", "info")]),
    ) for b in m["bloques"]]
    c.rows(filas)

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
