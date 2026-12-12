"""Estadísticas de gestión (historias 27, 28 y 29)."""

import streamlit as st

from app import auth
from app.data import repo
from app.ui.layout import datos_pendientes

d = datos_pendientes(repo)
from app.ui import components as c
from app.ui.layout import aviso_sin_datos, guard

aviso_sin_datos()
guard("Dirección")

c.page_header("Estadísticas", "Ocupación, demanda y cancelaciones del periodo", "Dirección")

f = st.columns([1, 1, 1.4])
f[0].date_input("Desde", value=d.date(2026, 11, 1))
f[1].date_input("Hasta", value=d.HOY)
esp = f[2].selectbox("Especialidad", ["Todas"] + [e["nombre"] for e in d.especialidades()])

con_horario = [x for x in d.ocupacion() if x[2] is not None]
prom = round(sum(x[2] for x in con_horario) / len(con_horario), 1)

k = st.columns(4)
k[0].markdown(c.kpi("Ocupación promedio", f"{prom}%", f"{len(d.ocupacion())} médicos", "trend"), unsafe_allow_html=True)
k[1].markdown(c.kpi("Servicios más pedidos", str(d.servicios_solicitados()[0][2]), d.servicios_solicitados()[0][0], "tag", "accent"), unsafe_allow_html=True)
k[2].markdown(c.kpi("Sin horario", str(sum(1 for x in d.ocupacion() if x[2] is None)), "médicos sin bloques", "clock", "warn"), unsafe_allow_html=True)
k[3].markdown(c.kpi("Cancelaciones", str(sum(g[2] for g in d.cancelaciones())), "en el periodo", "cancel", "danger"), unsafe_allow_html=True)

st.write("")
col_oc, col_serv = st.columns([1.3, 1], gap="large")

with col_oc, st.container(border=True):
    c.section("Porcentaje de ocupación por médico")
    filas = []
    for nombre, especialidad, pct, atendidas in d.ocupacion():
        if esp != "Todas" and especialidad != esp:
            continue
        etiqueta = "sin horario" if pct is None else f"{pct}%"
        filas.append(c.bar_row(nombre.replace("Lic. ", "").replace("Dra. ", "").replace("Dr. ", ""), pct or 0,
                               etiqueta, wide=True))
    st.markdown("".join(filas), unsafe_allow_html=True)

with col_serv, st.container(border=True):
    c.section("Servicios más solicitados")
    top_n = st.slider("Mostrar N", 3, len(d.servicios_solicitados()), 6)
    maximo = d.servicios_solicitados()[0][2]
    filas = [c.bar_row(s[0], s[2] / maximo * 100, str(s[2])) for s in d.servicios_solicitados()[:top_n]]
    st.markdown("".join(filas), unsafe_allow_html=True)

st.write("")
col_can, col_mot = st.columns(2, gap="large")

with col_can, st.container(border=True):
    c.section("Tasa de cancelación por especialidad")
    for grupo, agendadas, canceladas in d.cancelaciones():
        tasa = round(canceladas / agendadas * 100, 1)
        st.markdown(c.bar_row(grupo, tasa / 20 * 100, f"{tasa}%"), unsafe_allow_html=True)

with col_mot, st.container(border=True):
    c.section("Cancelaciones por motivo")
    total = sum(n for _, n in d.motivos_cancelacion())
    for motivo, n in d.motivos_cancelacion():
        st.markdown(c.bar_row(motivo, n / total * 100, str(n)), unsafe_allow_html=True)
