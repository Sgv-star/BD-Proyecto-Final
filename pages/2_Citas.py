"""Agendar, cancelar o reprogramar citas y consultar el historial (historias 6, 9 y 10)."""

import streamlit as st

from app import auth
from app.data import repo
from app.ui.layout import datos_pendientes

d = datos_pendientes(repo)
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
        col_f1, col_f2 = st.columns(2)
        esp = col_f1.selectbox("Especialidad", [e["nombre"] for e in d.especialidades() if e["activa"]])
        fecha = col_f2.date_input("Fecha", value=d.HOY)
        medicos = [m["nombre"] for m in d.disponibles(esp, fecha)]

        with st.form("nueva_cita", border=False):
            doc = st.text_input("Documento del paciente", placeholder="Ej. 1.112.345.678")
            tipo = st.selectbox("Tipo de consulta", [t["tipo"] for t in d.tipos_consulta()])
            medico = st.selectbox("Médico", medicos or ["Sin médicos disponibles"], disabled=not medicos)
            hora = st.selectbox("Hora", d.slots_del_dia(fecha))
            canal = st.radio("Canal de agendamiento", ["Presencial", "Teléfono", "WhatsApp"], horizontal=True)
            guardar = st.form_submit_button("Agendar cita", type="primary", use_container_width=True)

        if guardar:
            pac = d.paciente_por_doc(doc) if doc else None
            if not pac:
                st.error("Paciente no registrado. Búsquelo o regístrelo en «Pacientes».")
            elif not medicos:
                st.error("Sin médicos disponibles para esa especialidad en esa fecha.")
            else:
                try:
                    m = next(x for x in d._medicos() if x["nombre"] == medico)
                    id_at = d.agendar_cita(
                        paciente_id=pac["id"],
                        medico_id=m["id"],
                        tipo_consulta_nombre=tipo,
                        especialidad_nombre=esp,
                        fecha=fecha,
                        hora=hora,
                        canal=canal,
                        motivo=None,
                    )
                    st.success(f"Cita agendada (ID {id_at}): {pac['nombre']} · {tipo} con {medico} el {d.fecha_es(fecha)} a las {hora}.")
                except ValueError as exc:
                    st.error(str(exc))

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
    proximas = d.citas_semana()[:5]
    if not proximas:
        st.info("No hay citas programadas para los próximos 7 días.")
    cols = st.columns(len(proximas)) if proximas else []
    for col, cita in zip(cols, proximas):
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
        citas_prog = [x for x in d.citas_semana() if x["estado"] == "por llegar"]
        etiquetas = [f"{d.fecha_es(x['fecha'])} {x['hora']} · {d.paciente(x['paciente_id'])['nombre']}" for x in citas_prog]
        cita_etiqueta = st.selectbox("Cita", etiquetas or ["Sin citas programadas en la semana"])
        accion = st.radio("Acción", ["Cancelar", "Reprogramar"], horizontal=True)
        motivo = st.text_input("Motivo", placeholder="Obligatorio para cancelar")
        nueva_fecha = st.date_input("Nueva fecha", value=d.HOY, key="rep") if accion == "Reprogramar" else None
        hora_nueva = st.selectbox("Nueva hora", d.slots_del_dia(nueva_fecha or d.HOY)) if accion == "Reprogramar" else None
        if st.button("Aplicar cambio", type="primary"):
            citas_prog = [x for x in d.citas_semana() if x["estado"] == "por llegar"]
            if not citas_prog:
                st.error("No hay citas programadas para modificar.")
            else:
                cita_sel = next((x for x in citas_prog
                                 if f"{d.fecha_es(x['fecha'])} {x['hora']} · {d.paciente(x['paciente_id'])['nombre']}"
                                 == cita_etiqueta), None)
                if not cita_sel:
                    st.error("Seleccione una cita válida.")
                elif accion == "Cancelar" and not motivo.strip():
                    st.error("El motivo de cancelación es obligatorio.")
                else:
                    try:
                        if accion == "Cancelar":
                            d.cancelar_cita(cita_sel["id"], motivo.strip())
                            st.success(f"Cita cancelada (motivo: {motivo}).")
                            st.rerun()
                        else:
                            d.reprogramar_cita(cita_sel["id"], nueva_fecha, hora_nueva)
                            st.success(f"Cita reprogramada para {d.fecha_es(nueva_fecha)} a las {hora_nueva}.")
                            st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))

# ---------------------------------------------------------------- Historial
with tab_historial:
    with st.container(border=True):
        buscar = st.text_input("Consultar historial por documento", placeholder="Ej. 30010001")
        hist_pac = d.paciente_por_doc(buscar) if buscar else None
        if buscar and not hist_pac:
            st.warning("Paciente no registrado.")
            historial = []
        else:
            historial = d.historial_paciente(hist_pac["id"]) if hist_pac else []
            c.section(hist_pac["nombre"] if hist_pac else "Historial del paciente",
                      f"{hist_pac['tipo_doc']} {hist_pac['documento']}" if hist_pac
                      else "busque un paciente")
        filas = []
        for h in historial:
            filas.append(c.row(
                d.fecha_es(h["fecha"])[:3].capitalize(), h["tipo"],
                f"{d.fecha_es(h['fecha'])} · {h['hora']} · {h['medico']}",
                c.state_pill(h["estado"]),
            ))
        if filas:
            c.rows(filas)
        elif not buscar:
            c.note("Escriba un documento para ver las citas y turnos del paciente.")
