"""Cargar servicios, generar factura y registrar pago (historias 11, 12 y 13)."""

import streamlit as st

from app import auth
from app.data import repo
from app.ui.layout import datos_pendientes

d = datos_pendientes(repo)
from app.ui import components as c
from app.ui.layout import aviso_sin_datos, guard

aviso_sin_datos()
guard("Recepcionista")

c.page_header("Facturación", "Servicios de la atención, factura y registro de pagos", "Recepción")

# Factura seleccionada: la más reciente que aún tenga saldo pendiente
pendientes = [f for f in d.facturas() if f["estado"] != "pagada"]
if not pendientes:
    st.info("No hay facturas con saldo pendiente.")
    st.stop()
fac = pendientes[0]
pac = d.paciente(fac["paciente_id"])
total = fac["consulta"] - fac["descuento"] + fac["servicios"]
saldo = total - fac["pagado"]
cargos = [x for x in d.cargos() if x["id"] in fac["cargos"]]

col_izq, col_fact = st.columns([1.15, 1], gap="large")

# -------------------------------------------------- Servicios de la atención
with col_izq:
    with st.container(border=True):
        c.section("Cargar servicio adicional", "a la cuenta del paciente")
        with st.form("cargo", border=False):
            serv_name = st.selectbox("Servicio", [s["nombre"] for s in d.servicios() if s["activo"]])
            serv = next(s for s in d.servicios() if s["nombre"] == serv_name)
            h1, h2 = st.columns(2)
            cantidad = h1.number_input("Cantidad", min_value=1, value=1)
            h2.text_input("Valor unitario", value=d.dinero(serv["tarifa"]), disabled=True)
            if st.form_submit_button("Cargar a la cuenta", type="primary", use_container_width=True):
                try:
                    d.cargar_servicio(fac["id"], serv_name, cantidad)
                    st.success(f"{serv_name} cargado a la cuenta. Se incluirá en la factura.")
                except ValueError as exc:
                    st.error(str(exc))

    with st.container(border=True):
        c.section("Servicios cargados hoy")
        filas = []
        for x in d.cargos():
            filas.append(c.row(
                x["categoria"][:2].upper(),
                x["servicio"],
                f"{x['categoria']} · {x['fecha']} · cant. {x['cantidad']}",
                f'<span class="sv-strong">{c.esc(d.dinero(x["cantidad"] * x["unitario"]))}</span>',
            ))
        c.rows(filas)

# -------------------------------------------------- Factura
with col_fact:
    with st.container(border=True):
        head = st.columns([2, 1])
        head[0].markdown(f'<div class="sv-eyebrow">Factura</div><h3 style="margin:0">{c.esc(fac["num"])}</h3>',
                         unsafe_allow_html=True)
        head[1].markdown(f'<div style="text-align:right">{c.state_pill(fac["estado"])}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="sv-soft">{c.esc(pac["nombre"])} · {c.esc(fac["fecha"])}</div>',
                    unsafe_allow_html=True)
        st.write("")

        c.rows([
            c.row("🩺", "Consulta", "Valor de la consulta",
                  f'<span class="sv-strong">{c.esc(d.dinero(fac["consulta"]))}</span>'),
            c.row("💸", "Descuento", "Copago / convenio",
                  f'<span class="sv-strong" style="color:#B4690E">-{c.esc(d.dinero(fac["descuento"]))}</span>'),
        ] + [
            c.row("🧪", x["servicio"], f"cant. {x['cantidad']} × {d.dinero(x['unitario'])}",
                  f'<span class="sv-strong">{c.esc(d.dinero(x["cantidad"] * x["unitario"]))}</span>')
            for x in cargos
        ])
        st.write("")
        tot = st.columns(2)
        tot[0].markdown(c.kpi("Total factura", d.dinero(total), "consulta + servicios", "receipt"), unsafe_allow_html=True)
        tot[1].markdown(c.kpi("Saldo pendiente", d.dinero(saldo), "por cobrar", "wallet", "warn"), unsafe_allow_html=True)

    with st.container(border=True):
        c.section("Registrar pago")
        with st.form("pago", border=False):
            medio = st.selectbox("Medio de pago", [m["nombre"] for m in d.medios_pago() if m["activo"]])
            valor = st.number_input("Valor recibido", min_value=0, value=saldo, step=1000)
            ref = st.text_input("Referencia (opcional)")
            if st.form_submit_button("Registrar pago", type="primary", use_container_width=True):
                if valor >= saldo:
                    try:
                        d.registrar_pago(fac["numero_factura"], medio, float(valor), ref or None)
                        st.success(f"Pago registrado con {medio}. Factura pagada.")
                    except ValueError as exc:
                        st.error(str(exc))
                elif valor > 0:
                    try:
                        d.registrar_pago(fac["numero_factura"], medio, float(valor), ref or None)
                        st.warning(f"Pago parcial. Quedan {d.dinero(saldo - valor)} pendientes; registre la deuda.")
                    except ValueError as exc:
                        st.error(str(exc))
                else:
                    st.error("Ingrese un valor mayor que cero.")

st.write("")
with st.container(border=True):
    c.section("Últimas facturas")
    for f in d.facturas():
        p = d.paciente(f["paciente_id"])
        t = f["consulta"] - f["descuento"] + f["servicios"]
        st.markdown(c.row(
            f["num"][-3:], f"{f['num']} · {p['nombre']}", f"{f['fecha']} · {f['medio'] or 'sin pago'}",
            f'{c.state_pill(f["estado"])}<br/><span class="sv-soft">{c.esc(d.dinero(t))}</span>',
        ), unsafe_allow_html=True)
