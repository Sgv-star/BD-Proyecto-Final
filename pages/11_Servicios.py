"""Servicios adicionales, categorías y tarifas (historia 20)."""

import streamlit as st

from app import auth
from app.data import repo
from app.ui.layout import datos_pendientes

d = datos_pendientes(repo)
from app.ui import components as c
from app.ui.layout import aviso_sin_datos, guard

aviso_sin_datos()
guard("Administrador")

c.page_header("Servicios adicionales", "Laboratorio, rayos X, fisioterapia y vacunación", "Administración")

cat_icons = {"Laboratorio": "🧪", "Rayos X": "🩻", "Fisioterapia": "🦵", "Vacunación": "💉"}

k = st.columns(4)
for col, cat in zip(k, d.categorias_servicio()):
    n = sum(1 for s in d.servicios() if s["categoria"] == cat and s["activo"])
    col.markdown(c.kpi(cat, str(n), "servicios activos", "tag", "accent"), unsafe_allow_html=True)

st.write("")
col_lista, col_form = st.columns([1.25, 1], gap="large")

with col_lista, st.container(border=True):
    filtro = st.multiselect("Filtrar por categoría", d.categorias_servicio(), placeholder="Todas las categorías")
    c.section("Catálogo de servicios")
    filas = []
    for s in d.servicios():
        if filtro and s["categoria"] not in filtro:
            continue
        filas.append(c.row(
            cat_icons.get(s["categoria"], "•"), s["nombre"], s["categoria"],
            f'<span class="sv-strong">{c.esc(d.dinero(s["tarifa"]))}</span>'
            + (" " + c.pills([("Inactivo", "muted")]) if not s["activo"] else ""),
        ))
    c.rows(filas)

with col_form, st.container(border=True):
    c.section("Nuevo servicio")
    with st.form("servicio", border=False):
        nombre = st.text_input("Nombre")
        categoria = st.selectbox("Categoría", d.categorias_servicio())
        tarifa = st.number_input("Tarifa", min_value=0, value=45000, step=1000)
        if st.form_submit_button("Guardar servicio", type="primary", use_container_width=True):
            if not nombre.strip() or tarifa <= 0:
                st.error("Nombre y tarifa mayor que cero son obligatorios.")
            else:
                try:
                    d.crear_servicio(nombre.strip(), "", float(tarifa), categoria)
                    st.success(f"Servicio «{nombre}» guardado.")
                except ValueError as exc:
                    st.error(str(exc))
    c.note("Si un servicio ya tiene cargos registrados, solo puede desactivarse. "
           "Los cambios de tarifa aplican únicamente a cargos futuros.")
