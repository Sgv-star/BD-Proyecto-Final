"""Informes operativos con filtros (historias 24, 25 y 26)."""

import streamlit as st

from app import auth
from app.data import repo
from app.ui.layout import datos_pendientes

d = datos_pendientes(repo)
from app.ui import components as c
from app.ui.layout import aviso_sin_datos, guard

aviso_sin_datos()
guard("Dirección")

c.page_header("Informes", "Oferta de servicios, citas por paciente e ingresos mensuales", "Dirección")

tab_oferta, tab_citas, tab_ingresos = st.tabs(
    ["Servicios y especialidades", "Citas por paciente", "Ingresos por servicios"]
)

with tab_oferta:
    filtro = st.multiselect("Filtrar por categoría", d.categorias_servicio(), placeholder="Todas")
    st.write("")
    col1, col2 = st.columns(2, gap="large")
    with col1, st.container(border=True):
        c.section("Servicios disponibles")
        for s in d.servicios():
            if filtro and s["categoria"] not in filtro:
                continue
            st.markdown(c.row(s["nombre"][:2].upper(), s["nombre"], s["categoria"],
                              f'<span class="sv-strong">{c.esc(d.dinero(s["tarifa"]))}</span>'),
                        unsafe_allow_html=True)
    with col2, st.container(border=True):
        c.section("Especialidades", "número de médicos")
        for e in d.especialidades():
            st.markdown(c.row(e["nombre"][:2].upper(), e["nombre"], e["descripcion"],
                              c.pills([(f"{e['medicos']} médicos", "info")])),
                        unsafe_allow_html=True)

with tab_citas:
    f1, f2, f3 = st.columns([1.4, 1, 1])
    doc = f1.text_input("Documento del paciente", value="1.112.345.678")
    f2.date_input("Desde", value=d.date(2026, 10, 1))
    f3.date_input("Hasta", value=d.date(2026, 12, 31))
    pac = d.paciente_por_doc(doc)
    st.write("")
    with st.container(border=True):
        if not pac:
            st.warning("Paciente no registrado.")
        else:
            c.section(f"Citas de {pac['nombre']}", "rango seleccionado")
            filas = []
            for h in d.historial_paciente(pac["id"]):
                filas.append(c.row(
                    h["tipo"][:2].upper(), f"{d.fecha_es(h['fecha'])} · {h['hora']}",
                    f"{h['tipo']} · {h['medico']}", c.state_pill(h["estado"]),
                ))
            if filas:
                c.rows(filas)
            else:
                c.note(f"{pac['nombre']} no tiene citas registradas.")

with tab_ingresos:
    anio = st.selectbox("Año", [str(d.HOY.year)], label_visibility="collapsed")
    st.write("")
    with st.container(border=True):
        c.section("Consolidado mensual", f"año {anio}")
        facturado = sum(m[2] for m in d.ingresos_mensuales())
        recaudado = sum(m[3] for m in d.ingresos_mensuales())
        k = st.columns(3)
        k[0].markdown(c.kpi("Facturado", d.dinero(facturado), "servicios adicionales", "receipt"), unsafe_allow_html=True)
        k[1].markdown(c.kpi("Recaudado", d.dinero(recaudado), "efectivamente cobrado", "trend", "ok"), unsafe_allow_html=True)
        k[2].markdown(c.kpi("Pendiente", d.dinero(facturado - recaudado), "por cobrar", "wallet", "warn"), unsafe_allow_html=True)
        st.write("")
        encabezado = ("Mes", "Cargos", "Facturado", "Recaudado")
        st.markdown(
            f'<div class="sv-row" style="font-weight:700;color:#5F7480;font-size:.8rem">'
            f'<div style="flex:1">{encabezado[0]}</div>'
            f'<div style="width:90px;text-align:right">{encabezado[1]}</div>'
            f'<div style="width:120px;text-align:right">{encabezado[2]}</div>'
            f'<div style="width:120px;text-align:right">{encabezado[3]}</div></div>',
            unsafe_allow_html=True,
        )
        for mes, cant, fact, rec in d.ingresos_mensuales():
            st.markdown(
                f'<div class="sv-row"><div class="sv-strong" style="flex:1">{c.esc(mes)}</div>'
                f'<div style="width:90px;text-align:right">{cant}</div>'
                f'<div style="width:120px;text-align:right">{c.esc(d.dinero(fact))}</div>'
                f'<div style="width:120px;text-align:right;color:#12805C;font-weight:700">{c.esc(d.dinero(rec))}</div></div>',
                unsafe_allow_html=True,
            )
