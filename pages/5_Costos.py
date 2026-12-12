"""Consultar costos por tipo, descuentos de convenios y calcular el total (historias 2, 3 y 5)."""

import streamlit as st

from app import auth
from app.data import repo
from app.ui.layout import datos_pendientes

d = datos_pendientes(repo)
from app.ui import components as c
from app.ui.layout import aviso_sin_datos, guard

aviso_sin_datos()
guard("Recepcionista")

c.page_header("Costos y tarifas", "Tarifas vigentes, convenios y cálculo del valor a pagar", "Recepción")

# -------------------------------------------------- Tarifas por tipo
c.section("Costo por tipo de consulta")
cols = st.columns(len(d.tipos_consulta()))
for col, t in zip(cols, d.tipos_consulta()):
    col.markdown(c.kpi(t["tipo"], d.dinero(t["costo"]), f"{t['duracion']} min", "money"), unsafe_allow_html=True)

st.write("")
col_calc, col_conv = st.columns([1.1, 1], gap="large")

# -------------------------------------------------- Calculadora
with col_calc, st.container(border=True):
    c.section("Calcular el total de una consulta")
    with st.form("calc", border=False):
        doc = st.text_input("Documento del paciente", value="1.112.345.678")
        tipo = st.selectbox("Tipo de consulta", [t["tipo"] for t in d.tipos_consulta()])
        calcular = st.form_submit_button("Calcular", type="primary", use_container_width=True)

    pac = d.paciente_por_doc(doc) if doc else None
    if not pac:
        if calcular or doc:
            st.error("Paciente no registrado.")
    else:
        r = d.calcular_costo(pac, tipo)
        st.write("")
        st.markdown(f'<div class="sv-soft">Paciente: <b>{c.esc(pac["nombre"])}</b> · {c.esc(pac["categoria"])}</div>',
                    unsafe_allow_html=True)
        filas = st.columns(3)
        filas[0].markdown(c.kpi("Costo base", d.dinero(r["base"]), tipo, "receipt"), unsafe_allow_html=True)
        filas[1].markdown(c.kpi("Descuento", d.dinero(r["descuento"]), r["detalle"], "percent", "warn"), unsafe_allow_html=True)
        filas[2].markdown(c.kpi("Total a pagar", d.dinero(r["total"]), "valor final", "wallet", "ok"), unsafe_allow_html=True)

# -------------------------------------------------- Convenios
with col_conv, st.container(border=True):
    c.section("Descuentos por convenio", "empresas")
    filas = []
    for conv in d.convenios():
        vigente = d.convenio_vigente(conv)
        tono = "ok" if vigente else "danger"
        filas.append(c.row(
            f"{conv['descuento']}%", conv["empresa"],
            f"{conv['beneficios']} · vence {d.fecha_es(conv['fin'])}",
            c.pills([("Vigente" if vigente else "Vencido", tono)]),
        ))
    c.rows(filas)
    st.write("")
    c.note("El descuento solo se aplica si el convenio está vigente (fecha de fin posterior a hoy). "
           "Los pacientes afiliados pagan copago según su afiliación.")
