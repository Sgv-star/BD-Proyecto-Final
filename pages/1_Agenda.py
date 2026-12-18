"""Agenda diaria del centro y disponibilidad de médicos (historias 1 y 6)."""

import streamlit as st

from app import auth
from app.data import repo
from app.ui.layout import datos_pendientes

d = datos_pendientes(repo)
from app.ui import components as c
from app.ui.layout import aviso_sin_datos, guard

u = auth.actual()
aviso_sin_datos()
guard("Recepcionista")

c.page_header("Agenda médica", d.fecha_larga(d.HOY) + " · jornada 07:00 – 18:00", "Recepción")

# -------------------------------------------------- KPIs del día
citas = d.citas_hoy()
programadas = sum(1 for x in citas if x["estado"] in ("programada", "por llegar"))
en_curso = sum(1 for x in citas if x["estado"] == "en curso")
finalizadas = sum(1 for x in citas if x["estado"] == "finalizada")
ocupacion = round(len(citas) / 33 * 100)

k = st.columns(4)
k[0].markdown(c.kpi("Citas de hoy", str(len(citas)), "8 médicos en turno", "calendar"), unsafe_allow_html=True)
k[1].markdown(c.kpi("Por llegar", str(programadas), "programadas", "clock", "accent"), unsafe_allow_html=True)
k[2].markdown(c.kpi("En consulta", str(en_curso), "en curso ahora", "stethoscope", "warn"), unsafe_allow_html=True)
k[3].markdown(c.kpi("Ocupación", f"{ocupacion}%", f"{finalizadas} atendidas", "trend", "ok"), unsafe_allow_html=True)

st.write("")

col_agenda, col_doctores = st.columns([1.6, 1], gap="large")

# -------------------------------------------------- Agenda del día
with col_agenda:
    with st.container(border=True):
        c.section("Agenda del día", "por médico")
        filtro = st.multiselect("Filtrar médicos", [m["nombre"] for m in d._medicos()],
                                placeholder="Todos los médicos", label_visibility="collapsed")
        filas = []
        for cita in citas:
            med = d.medico(cita["medico_id"])
            pac = d.paciente(cita["paciente_id"])
            if filtro and med["nombre"] not in filtro:
                continue
            end = (
                f'<div style="display:flex;gap:.5rem;align-items:center;justify-content:flex-end">'
                f'{c.state_pill(cita["estado"])}'
                f'<span class="sv-soft">{c.esc(med["consultorio"] and "Cons. " + med["consultorio"])}</span></div>'
            )
            filas.append(
                f'<div class="sv-slot"><div class="sv-slot-time">{c.esc(cita["hora"])}</div>'
                f'<div class="sv-slot-body">{c.row(c.avatar_initials(pac["nombre"]), pac["nombre"], c.esc(med["nombre"]) + " · " + c.esc(cita["tipo"]), end)}</div></div>'
            )
        if filas:
            st.markdown(f'<div>{"".join(filas)}</div>', unsafe_allow_html=True)
        else:
            st.info("No hay citas que coincidan con el filtro.")

# -------------------------------------------------- Disponibilidad por especialidad
with col_doctores:
    with st.container(border=True):
        c.section("Médicos disponibles", "por especialidad")
        activas = [e["nombre"] for e in d.especialidades() if e["activa"]]
        esp = st.selectbox("Especialidad", activas) if activas else None
        fecha = st.date_input("Fecha", value=d.HOY)
        disponibles = d.disponibles(esp, fecha) if esp else []
        bloques = []
        for m in disponibles:
            horario = ", ".join(f"{b[0]} {b[1]}–{b[2]}" for b in m["bloques"])
            end = c.pills([("Consultorio " + m["consultorio"], "info")])
            bloques.append(c.row(c.avatar_initials(m["nombre"]), m["nombre"], horario, end))
        if bloque_html := "".join(bloques):
            c.rows(bloques)
            st.write("")
            if st.button("Agendar cita", type="primary", use_container_width=True):
                st.success("Seleccione la hora en «Citas» del menú lateral para confirmar.")
        else:
            st.warning("Sin médicos disponibles")
            c.note("No hay médicos activos para esta especialidad en la fecha elegida. "
                   "Pruebe otra especialidad o registre la atención en «Sala de espera».")
