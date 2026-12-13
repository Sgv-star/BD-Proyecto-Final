"""Deudas, abonos y codeudores (historias 14 y 15)."""

import streamlit as st

from app import auth
from app.data import repo
from app.data import db
from app.ui.layout import datos_pendientes

d = datos_pendientes(repo)
from app.ui import components as c
from app.ui.layout import aviso_sin_datos, guard

aviso_sin_datos()
guard("Recepcionista")


def estado_deuda(dd: dict) -> str:
    if dd["saldo"] <= 0:
        return "Saldada"
    if dd["vence"] < d.HOY:
        return "Vencida"
    return "Vigente"


c.page_header("Deudas de pacientes", "Saldos pendientes, vencimientos y codeudores", "Recepción")

lista = [(dd, estado_deuda(dd)) for dd in d.deudas()]
total = sum(dd["saldo"] for dd, _ in lista)
vencido = sum(dd["saldo"] for dd, e in lista if e == "Vencida")

k = st.columns(3)
k[0].markdown(c.kpi("Cartera total", d.dinero(total),
              f"{len(lista)} deuda" + ("" if len(lista) == 1 else "s"), "wallet"),
              unsafe_allow_html=True)
k[1].markdown(c.kpi("Vencido", d.dinero(vencido), "requiere gestión", "debt", "danger"), unsafe_allow_html=True)
k[2].markdown(c.kpi("Vigente", d.dinero(total - vencido), "dentro del plazo", "clock", "ok"), unsafe_allow_html=True)

st.write("")
col_lista, col_acciones = st.columns([1.5, 1], gap="large")

with col_lista, st.container(border=True):
    c.section("Deudas registradas")
    filas = []
    for dd, est in lista:
        pac = d.paciente(dd["paciente_id"])
        codeu = ", ".join(d.paciente(x)["nombre"].split()[0] for x in dd["codeudores"]) or "—"
        filas.append(f"""
        <div class="sv-row">
          <div class="sv-avatar">{c.esc(c.avatar_initials(pac["nombre"]))}</div>
          <div class="sv-grow">
            <div class="sv-strong">{c.esc(pac["nombre"])}</div>
            <div class="sv-soft">{c.esc(dd["factura"])} · vence {c.esc(d.fecha_es(dd["vence"]))} · codeudores: {c.esc(codeu)}</div>
          </div>
          <div class="sv-end">
            <div class="sv-strong">{c.esc(d.dinero(dd["saldo"]))}</div>
            <div style="margin-top:.2rem">{c.state_pill(est)}</div>
          </div>
        </div>""")
    c.rows(filas)

with col_acciones:
    with st.container(border=True):
        c.section("Registrar abono")
        etiquetas = {f"{dd['factura']} · {d.paciente(dd['paciente_id'])['nombre']}": dd for dd, _ in lista}
        sel = st.selectbox("Deuda", list(etiquetas) or ["Sin deudas registradas"])
        monto = st.number_input("Valor del abono", min_value=0, value=20000, step=5000)
        if st.button("Registrar abono", type="primary", use_container_width=True):
            if sel not in etiquetas:
                st.error("No hay deudas registradas.")
            else:
                objetivo = etiquetas[sel]
                try:
                    nro = db.consulta_uno(
                        "SELECT numero_factura FROM deuda WHERE id_deuda = %s",
                        (objetivo["id"],),
                    )["numero_factura"]
                    d.registrar_abono(nro, float(monto), "Efectivo", "ABONO")
                    if monto >= objetivo["saldo"]:
                        st.success("Deuda saldada.")
                    else:
                        st.info(f"Abono registrado. Nuevo saldo: {d.dinero(objetivo['saldo'] - monto)}.")
                except ValueError as exc:
                    st.error(str(exc))

    with st.container(border=True):
        c.section("Asociar codeudor")
        deudas_vig = [f"{dd['factura']}" for dd, e in lista if e != "Saldada"]
        factura_sel = st.selectbox("Deuda vigente", deudas_vig or ["Sin deudas vigentes"])
        codeudor_nombre = st.selectbox("Codeudor", [p["nombre"] for p in d._pacientes_detalle()])
        if st.button("Asociar codeudor", use_container_width=True):
            if factura_sel not in deudas_vig:
                st.error("No hay deudas vigentes.")
            else:
                try:
                    # Buscar el paciente de la factura y el codeudor por nombre
                    deuda_sel = next(dd for dd, e in lista if dd["factura"] == factura_sel)
                    codeudor = next(p for p in d._pacientes_detalle() if p["nombre"] == codeudor_nombre)
                    d.asociar_codeudor(deuda_sel["paciente_id"], codeudor["id"])
                    st.success(f"{codeudor_nombre} asociado como codeudor de la factura {factura_sel}.")
                except ValueError as exc:
                    st.error(str(exc))
