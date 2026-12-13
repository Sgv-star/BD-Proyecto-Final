"""Definir descuentos, beneficios y vigencia de convenios (historia 17)."""

import streamlit as st

from app import auth
from app.data import repo
from app.ui.layout import datos_pendientes

d = datos_pendientes(repo)
from app.ui import components as c
from app.ui.layout import aviso_sin_datos, guard

aviso_sin_datos()
guard("Administrador")

c.page_header("Convenios empresariales", "Descuentos, beneficios y vigencia por empresa", "Administración")

col_lista, col_form = st.columns([1.15, 1], gap="large")

with col_lista:
    for conv in d.convenios():
        vig = d.convenio_vigente(conv)
        with st.container(border=True):
            top = st.columns([3, 1])
            top[0].markdown(f"**{c.esc(conv['empresa'])}**  \n"
                            f'<span class="sv-soft">NIT {c.esc(conv["nit"])}</span>', unsafe_allow_html=True)
            top[1].markdown(f'<div style="text-align:right">{c.state_pill("Vigente" if vig else "Vencido")}</div>',
                            unsafe_allow_html=True)
            st.markdown(
                c.pills([
                    (f"{conv['descuento']}% descuento", "ok" if vig else "muted"),
                    (f"{d.fecha_es(conv['inicio'])} → {d.fecha_es(conv['fin'])}", "info"),
                ]),
                unsafe_allow_html=True,
            )
            st.markdown(f'<div class="sv-soft" style="margin-top:.5rem">{c.esc(conv["beneficios"])}</div>',
                        unsafe_allow_html=True)

with col_form, st.container(border=True):
    c.section("Crear / editar convenio")
    with st.form("convenio", border=False):
        empresa = st.selectbox("Empresa", [x["empresa"] for x in d.convenios()] + ["Nueva empresa…"])
        nit = st.text_input("NIT de la empresa")
        razon = st.text_input("Razón social")
        descuento = st.slider("Porcentaje de descuento", 0, 100, 15)
        beneficios = st.text_area("Beneficios", height=80)
        f1, f2 = st.columns(2)
        inicio = f1.date_input("Fecha de inicio", value=d.date(2026, 1, 1))
        fin = f2.date_input("Fecha de fin", value=d.date(2026, 12, 31))
        if st.form_submit_button("Guardar convenio", type="primary", use_container_width=True):
            if fin < inicio:
                st.error("La fecha de fin no puede ser anterior a la de inicio.")
            elif empresa == "Nueva empresa…" and (not nit or not razon):
                st.error("NIT y razón social son obligatorios para una empresa nueva.")
            else:
                try:
                    u = auth.actual()
                    id_emp = nit if empresa == "Nueva empresa…" else None
                    razon_s = razon if empresa == "Nueva empresa…" else empresa
                    d.crear_convenio(
                        nit_empresa=id_emp or "999999999-0",
                        razon_social_empresa=razon_s,
                        porcentaje_descuento=float(descuento),
                        beneficios=beneficios,
                        fecha_inicio=inicio,
                        fecha_fin=fin,
                        id_administrativo=u["id"],
                    )
                    st.success("Convenio guardado. El descuento se aplicará a los pacientes de esa empresa.")
                except ValueError as exc:
                    st.error(str(exc))
