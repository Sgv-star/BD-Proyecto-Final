"""Panel ejecutivo de la dirección."""

import streamlit as st

from app import auth
from app.data import repo
from app.ui.layout import datos_pendientes

d = datos_pendientes(repo)
from app.ui import components as c
from app.ui.layout import aviso_sin_datos, guard

aviso_sin_datos()
guard("Dirección")

c.page_header("Resumen ejecutivo",
              f"Indicadores del Centro Médico · {d.MESES_ES[d.HOY.month - 1]} {d.HOY.year}",
              "Dirección")

facturado = sum(m[2] for m in d.ingresos_mensuales())
recaudado = sum(m[3] for m in d.ingresos_mensuales())
cartera = sum(dd["saldo"] for dd in d.deudas())
total_agendadas = sum(g[1] for g in d.cancelaciones())
total_cancel = sum(g[2] for g in d.cancelaciones())
tasa_cancel = round(total_cancel / total_agendadas * 100, 1)

k = st.columns(4)
k[0].markdown(c.kpi("Servicios facturados", d.dinero(facturado), f"año {d.HOY.year}", "receipt"),
              unsafe_allow_html=True)
k[1].markdown(c.kpi("Recaudado", d.dinero(recaudado), f"{round(recaudado / facturado * 100)}% del total", "trend", "ok"), unsafe_allow_html=True)
k[2].markdown(c.kpi("Cartera pendiente", d.dinero(cartera), "por cobrar", "wallet", "warn"), unsafe_allow_html=True)
k[3].markdown(c.kpi("Tasa de cancelación", f"{tasa_cancel}%", f"{total_cancel} de {total_agendadas} citas", "cancel", "danger"), unsafe_allow_html=True)

st.write("")
col_ing, col_top = st.columns([1.5, 1], gap="large")

with col_ing, st.container(border=True):
    c.section("Ingresos por servicios adicionales", "mensual")
    maximo = max(m[2] for m in d.ingresos_mensuales())
    filas = [c.bar_row(m[0], m[2] / maximo * 100, d.dinero(m[2])) for m in d.ingresos_mensuales()]
    st.markdown("".join(filas), unsafe_allow_html=True)

with col_top, st.container(border=True):
    c.section("Servicios más solicitados")
    maximo = d.servicios_solicitados()[0][2]
    filas = [c.bar_row(s[0], s[2] / maximo * 100, str(s[2])) for s in d.servicios_solicitados()[:6]]
    st.markdown("".join(filas), unsafe_allow_html=True)

st.write("")
col_a, col_b = st.columns(2, gap="large")

with col_a, st.container(border=True):
    c.section("Ocupación de médicos", "atenciones vs. cupos")
    for nombre, esp, pct, _min in d.ocupacion()[:6]:
        etiqueta = "sin horario" if pct is None else f"{pct}%"
        st.markdown(c.bar_row(nombre.replace("Dra. ", "").replace("Dr. ", "").replace("Lic. ", ""),
                              pct or 0, etiqueta, wide=True),
                    unsafe_allow_html=True)

with col_b, st.container(border=True):
    c.section("Citas del día", "próximas 6")
    for cita in d.citas_hoy()[:6]:
        pac = d.paciente(cita["paciente_id"])
        st.markdown(c.row(cita["hora"][:5], pac["nombre"], pac["documento"],
                          c.state_pill(cita["estado"])),
                    unsafe_allow_html=True)

st.write("")
with st.container(border=True):
    c.section("Motivos de cancelación", "últimos 30 días")
    maximo = d.motivos_cancelacion()[0][1]
    for motivo, n in d.motivos_cancelacion():
        st.markdown(c.bar_row(motivo, n / maximo * 100, str(n), wide=True), unsafe_allow_html=True)
