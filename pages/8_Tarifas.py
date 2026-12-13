"""Modificar el costo de cada tipo de consulta (historia 16)."""

import streamlit as st

from app import auth
from app.data import repo
from app.ui.layout import datos_pendientes

d = datos_pendientes(repo)
from app.ui import components as c
from app.ui.layout import aviso_sin_datos, guard

aviso_sin_datos()
guard("Administrador")

c.page_header("Tarifas de consulta", "Actualice el costo por tipo; no afecta facturas ya emitidas", "Administración")

col_lista, col_edit = st.columns([1.1, 1], gap="large")

with col_lista, st.container(border=True):
    c.section("Tarifas vigentes")
    filas = []
    for t in d.tipos_consulta():
        filas.append(c.row(
            t["tipo"][:2].upper(), t["tipo"], f"Duración {t['duracion']} min",
            f'<span class="sv-strong">{c.esc(d.dinero(t["costo"]))}</span>',
        ))
    c.rows(filas)
    st.write("")
    c.note("Las facturas ya emitidas conservan el valor con el que fueron generadas. "
           "El cambio aplica únicamente a las citas nuevas.")

with col_edit, st.container(border=True):
    c.section("Actualizar tarifa")
    with st.form("tarifa", border=False):
        tipo = st.selectbox("Tipo de consulta", [t["tipo"] for t in d.tipos_consulta()])
        actual = next(t["costo"] for t in d.tipos_consulta() if t["tipo"] == tipo)
        nuevo = st.number_input("Nuevo costo", min_value=0, value=actual, step=1000)
        if st.form_submit_button("Guardar tarifa", type="primary", use_container_width=True):
            if nuevo <= 0:
                st.error("El costo debe ser mayor que cero.")
            else:
                try:
                    n = d.actualizar_tarifa(tipo, float(nuevo))
                    st.success(f"Tarifa de {tipo} actualizada a {d.dinero(nuevo)}. Registrado por {auth.actual()['nombre']}.")
                except ValueError as exc:
                    st.error(str(exc))
