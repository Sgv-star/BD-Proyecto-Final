"""Registro de llegada y atención sin cita previa (historias 7 y 8)."""

import streamlit as st

from app import auth
from app.data import repo
from app.ui.layout import datos_pendientes

d = datos_pendientes(repo)
from app.ui import components as c
from app.ui.layout import aviso_sin_datos, guard

aviso_sin_datos()
guard("Recepcionista")

c.page_header("Sala de espera", "Registre la llegada de las citas y asigne turnos sin cita", "Recepción")

llegadas = [x for x in d.citas_hoy() if x["estado"] in ("programada", "por llegar")]
k = st.columns(4)
k[0].markdown(c.kpi("Por llegar", str(len(llegadas)), "citas programadas hoy", "clock"), unsafe_allow_html=True)
k[1].markdown(c.kpi("En espera", str(len(d.turnos())), "turnos sin cita", "waiting", "warn"), unsafe_allow_html=True)
k[2].markdown(c.kpi("Con prioridad", str(sum(1 for t in d.turnos() if t["prioridad"] == "Alta")), "urgencias", "zap", "danger"), unsafe_allow_html=True)
k[3].markdown(c.kpi("Atendidos", "2", "en el turno actual", "check", "ok"), unsafe_allow_html=True)

st.write("")
col_llegada, col_turno = st.columns([1.35, 1], gap="large")

# ---------------------------------------------------------------- Llegadas
with col_llegada, st.container(border=True):
    c.section("Control de llegada", d.fecha_larga(d.HOY))
    filas = []
    for cita in d.citas_hoy():
        if cita["estado"] not in ("programada", "por llegar", "en curso"):
            continue
        pac = d.paciente(cita["paciente_id"])
        med = d.medico(cita["medico_id"])
        estado = c.state_pill(cita["estado"]) if cita["estado"] == "en curso" else c.state_pill("por llegar")
        filas.append(c.row(
            c.avatar_initials(pac["nombre"]), pac["nombre"],
            f"{cita['hora']} · {med['nombre']} · Cons. {med['consultorio']}",
            estado,
        ))
    c.rows(filas)
    st.write("")
    opciones = [f"{x['hora']} · {d.paciente(x['paciente_id'])['nombre']}" for x in d.citas_hoy() if x["estado"] == "programada"]
    llegada_sel = st.selectbox("Registrar llegada de",
                 opciones or ["No hay citas programadas pendientes"],
                 label_visibility="collapsed")
    if st.button("Registrar llegada", type="primary", use_container_width=True):
        citas_prog = [x for x in d.citas_hoy() if x["estado"] in ("programada", "por llegar")]
        cita_sel = next((x for x in citas_prog
                         if f"{x['hora']} · {d.paciente(x['paciente_id'])['nombre']}" == llegada_sel), None)
        if not cita_sel:
            st.error("No hay cita seleccionada.")
        else:
            try:
                d.registrar_llegada(cita_sel["id"])
                st.success(f"Llegada registrada a las {d.AHORA:%H:%M}. La cita pasó a «en curso».")
                c.note("Si la cita está cancelada, es de otra fecha o la llegada ya fue registrada, "
                       "el sistema impide el cambio y muestra el motivo.")
            except ValueError as exc:
                st.error(str(exc))

# ---------------------------------------------------------------- Sin cita
with col_turno, st.container(border=True):
    c.section("Atención sin cita", "turnos")
    with st.form("turno", border=False):
        doc = st.text_input("Documento del paciente", placeholder="Ej. 10.223.344")
        tipo = st.selectbox("Tipo", [t["tipo"] for t in d.tipos_consulta()])
        prioridad = st.radio("Prioridad", ["Normal", "Alta (urgencias)"], horizontal=True)
        crear = st.form_submit_button("Asignar turno", type="primary", use_container_width=True)
    if crear:
        pac = d.paciente_por_doc(doc)
        if not pac:
            st.error("Paciente no registrado. Regístrelo en «Pacientes».")
        else:
            try:
                # Asignar al primer médico activo con horario activo hoy.
                dias = ["lunes","martes","miercoles","jueves","viernes","sabado","domingo"]
                dia = dias[d.HOY.weekday()]
                horarios_hoy = [h for h in d.horarios() if h.get("activo") and str(h.get("dia", "")).lower() == dia]
                med_sel = None
                for h in horarios_hoy:
                    med_sel = d.medico(h["medico_id"])
                    if med_sel:
                        break
                if not med_sel:
                    st.error("No hay médicos con horario activo hoy para asignar el turno.")
                else:
                    id_at = d.asignar_turno(
                        paciente_id=pac["id"],
                        medico_id=med_sel["id"],
                        tipo_consulta_nombre=tipo,
                        especialidad_nombre=None,
                        prioridad=prioridad,
                        motivo=None,
                    )
                    st.success(f"Turno asignado (atención #{id_at}). {pac['nombre']} pasa a la cola de espera con {med_sel['nombre']}.")
                    st.rerun()
            except ValueError as exc:
                st.error(str(exc))

    st.write("")
    c.section("Cola de turnos")
    orden = sorted(d.turnos(), key=lambda t: (t["prioridad"] != "Alta", t["num"]))
    filas = []
    for t in orden:
        pac = d.paciente(t["paciente_id"])
        prio = c.pills([("Urgencia", "danger")]) if t["prioridad"] == "Alta" else c.pills([("Normal", "muted")])
        filas.append(c.row(f"#{t['num']}", pac["nombre"], f"Ingreso {t['hora']} · {prio}", c.state_pill(t["estado"])))
    c.rows(filas)
