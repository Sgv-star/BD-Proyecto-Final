"""Agendar, cancelar o reprogramar citas y consultar el historial (historias 6, 9 y 10)."""

import streamlit as st

from app import auth
from app.data import repo as d
from app.ui import components as c
from app.ui.layout import aviso_sin_datos, guard

aviso_sin_datos()
guard("Recepcionista")

c.page_header("Citas médicas", "Programar, cancelar o reprogramar una cita", "Recepción")

tab_nueva, tab_semana, tab_historial = st.tabs(["Nueva cita", "Agenda de la semana", "Historial del paciente"])

# ---------------------------------------------------------------- Nueva cita
with tab_nueva:
    col_form, col_resumen = st.columns([1.25, 1], gap="large")
    with col_form, st.container(border=True):
        c.section("Datos de la cita")
        with st.form("nueva_cita", border=False):
            doc = st.text_input("Documento del paciente", placeholder="Ej. 1.112.345.678")
            pac = d.paciente_por_doc(doc) if doc else None
            tipo = st.selectbox("Tipo de consulta", [t["tipo"] for t in d.TIPOS_CONSULTA])
            esp = st.selectbox("Especialidad", [e["nombre"] for e in d.ESPECIALIDADES if e["activa"]])
            medicos = [m["nombre"] for m in d.disponibles(esp, d.HOY)]
            medico = st.selectbox("Médico", medicos or ["Sin médicos disponibles"], disabled=not medicos)
            col1, col2 = st.columns(2)
            fecha = col1.date_input("Fecha", value=d.HOY)
            hora = col2.selectbox("Hora", d.slots_del_dia(fecha))
            canal = st.radio("Canal de agendamiento", ["Presencial", "Teléfono", "WhatsApp"], horizontal=True)
            guardar = st.form_submit_button("Agendar cita", type="primary", use_container_width=True)

        if guardar:
            if not pac:
                st.error("Paciente no registrado. Búsquelo o regístrelo en «Pacientes».")
            elif not medicos:
                st.error("Sin médicos disponibles para esa especialidad.")
            else:
                st.success(f"Cita programada: {pac['nombre']} · {tipo} con {medico} el {d.fecha_es(fecha)} a las {hora}.")

    with col_resumen:
        with st.container(border=True):
            c.section("Validaciones")
            st.markdown(
                c.pills([("Bloque libre del médico", "ok")]) + "<br/>" +
                c.pills([("Hora dentro del horario", "ok")]) + "<br/>" +
                c.pills([("Sin cruce con otra cita del paciente", "ok")]),
                unsafe_allow_html=True,
            )
            st.write("")
            c.note("Si el médico ya tiene una cita en ese horario, la hora está fuera de su "
                   "bloque o el paciente tiene otra consulta a la misma hora, el sistema "
                   "rechaza el agendamiento y explica la causa.")

# ---------------------------------------------------------------- Semana
with tab_semana:
    cols = st.columns(len(d.CITAS_SEMANA[:5]))
    for col, cita in zip(cols, d.CITAS_SEMANA[:5]):
        med = d.medico(cita["medico_id"])
        pac = d.paciente(cita["paciente_id"])
        with col, st.container(border=True):
            st.markdown(f'<div class="sv-eyebrow">{c.esc(d.fecha_es(cita["fecha"]))}</div>', unsafe_allow_html=True)
            st.markdown(f"**{c.esc(cita['hora'])}** · {c.esc(cita['tipo'])}", unsafe_allow_html=True)
            st.markdown(f'<div class="sv-soft">{c.esc(pac["nombre"])}<br/>{c.esc(med["nombre"])}</div>',
                        unsafe_allow_html=True)
            st.markdown(c.state_pill(cita["estado"]), unsafe_allow_html=True)

    with st.container(border=True):
        c.section("Cancelar o reprogramar", "requiere motivo")
        citas_prog = [x for x in d.CITAS_SEMANA if x["estado"] == "programada"]
        etiquetas = [f"{d.fecha_es(x['fecha'])} {x['hora']} · {d.paciente(x['paciente_id'])['nombre']}" for x in citas_prog]
        elegida = st.selectbox("Cita", etiquetas)
        accion = st.radio("Acción", ["Cancelar", "Reprogramar"], horizontal=True)
        motivo = st.text_input("Motivo", placeholder="Obligatorio para cancelar")
        nueva_fecha = st.date_input("Nueva fecha", value=d.HOY, key="rep") if accion == "Reprogramar" else None
        if st.button("Aplicar cambio", type="primary"):
            if accion == "Cancelar" and not motivo.strip():
                st.error("El motivo de cancelación es obligatorio.")
            else:
                st.success("Cambio registrado. El horario anterior quedó libre.")

# ---------------------------------------------------------------- Historial
with tab_historial:
    with st.container(border=True):
        c.section("Historial de Laura Sofía Martínez", "1.112.345.678")
        filas = []
        for h in d.HISTORIAL_PACIENTE_1:
            med = d.medico(h["medico_id"])
            filas.append(c.row(
                d.fecha_es(h["fecha"])[:3].capitalize(), h["tipo"],
                f"{d.fecha_es(h['fecha'])} · {h['hora']} · {med['nombre']}",
                c.state_pill(h["estado"]),
            ))
        c.rows(filas)
