"""Servicios de atenciones en curso, facturas, pagos y registro de deudas."""

from datetime import timedelta

import streamlit as st

from app.data import repo
from app.ui import components as c
from app.ui.layout import aviso_sin_datos, datos_pendientes, guard

d = datos_pendientes(repo)
aviso_sin_datos()
guard("Recepcionista")

c.page_header("Facturación", "Servicios de la atención, factura y registro de pagos", "Recepción")

# Servicios se cargan mientras la atención sigue abierta; al generar la factura,
# repo cierra la atención y congela los importes en la factura.
facturas = d.facturas()
desde = st.date_input("Buscar atenciones sin factura desde", value=d.HOY - timedelta(days=30), max_value=d.HOY)
sin_factura = d.atenciones_sin_factura(desde)

with st.container(border=True):
    c.section("Atenciones en curso", "cargue servicios y cierre la atención para facturar")
    if not sin_factura:
        st.info("No hay atenciones en curso pendientes de facturación.")
    else:
        opciones = {
            f"{a['paciente']} · {a['tipo']} · {a['hora']} · #{a['id']}": a
            for a in sin_factura
        }
        etiqueta = st.selectbox("Atención", list(opciones))
        atencion = opciones[etiqueta]
        cargos_atencion = [x for x in d.cargos(desde) if x["cita_id"] == atencion["id"]]

        izquierda, derecha = st.columns([1.1, 1], gap="large")
        with izquierda:
            with st.form("cargo_servicio", border=False):
                activos = [s for s in d.servicios() if s["activo"]]
                if activos:
                    servicio = st.selectbox("Servicio adicional", [s["nombre"] for s in activos])
                    seleccionado = next(s for s in activos if s["nombre"] == servicio)
                    cantidad = st.number_input("Cantidad", min_value=1, value=1, step=1)
                    st.text_input("Valor unitario", value=d.dinero(seleccionado["tarifa"]), disabled=True)
                    if st.form_submit_button("Cargar a la atención", type="primary", use_container_width=True):
                        try:
                            d.cargar_servicio(
                                atencion["id"], servicio, int(cantidad),
                                fecha_atencion=atencion["fecha"],
                            )
                            st.success("Servicio cargado a la cuenta del paciente.")
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))
                else:
                    st.info("No hay servicios activos en el catálogo.")

        with derecha:
            c.section("Servicios cargados")
            if cargos_atencion:
                c.rows([
                    c.row(
                        x["categoria"][:2].upper(),
                        x["servicio"],
                        f"Cant. {x['cantidad']} × {d.dinero(x['unitario'])}",
                        f'<span class="sv-strong">{c.esc(d.dinero(x["cantidad"] * x["unitario"]))}</span>',
                    )
                    for x in cargos_atencion
                ])
            else:
                st.caption("Aún no hay servicios adicionales cargados.")

        if st.button("Cerrar atención y generar factura", type="primary", use_container_width=True):
            try:
                numero = d.generar_factura(atencion["id"], atencion["fecha"])
                st.success(f"Atención finalizada. Se generó la factura FAC-{numero:05d}.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))

st.write("")
pendientes = [f for f in facturas if f["estado"] != "pagada"]
if pendientes:
    etiquetas_factura = {f["num"]: f for f in pendientes}
    seleccion = st.selectbox("Factura pendiente", list(etiquetas_factura))
    fac = etiquetas_factura[seleccion]
    paciente = d.paciente(fac["paciente_id"])
    total = fac["consulta"] - fac["descuento"] + fac["servicios"]
    saldo = max(total - fac["pagado"], 0)
    cargos = [x for x in d.cargos(d.HOY - timedelta(days=3650)) if x["cita_id"] == fac["atencion_id"]]

    col_izq, col_fact = st.columns([1.15, 1], gap="large")
    with col_izq, st.container(border=True):
        c.section("Detalle de servicios")
        if cargos:
            c.rows([
                c.row(
                    x["categoria"][:2].upper(), x["servicio"],
                    f"Cant. {x['cantidad']} × {d.dinero(x['unitario'])}",
                    f'<span class="sv-strong">{c.esc(d.dinero(x["cantidad"] * x["unitario"]))}</span>',
                )
                for x in cargos
            ])
        else:
            st.caption("Esta factura no incluye servicios adicionales.")

    with col_fact, st.container(border=True):
        st.markdown(
            f'<div class="sv-eyebrow">Factura</div><h3 style="margin:0">{c.esc(fac["num"])}</h3>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="sv-soft">{c.esc(paciente["nombre"])} · {c.esc(fac["fecha"])}</div>',
            unsafe_allow_html=True,
        )
        c.rows([
            c.row("🩺", "Consulta", "Valor de la consulta", d.dinero(fac["consulta"])),
            c.row("💸", "Descuento", "Copago / convenio", f"-{d.dinero(fac['descuento'])}"),
            c.row("🧪", "Servicios", "Servicios adicionales", d.dinero(fac["servicios"])),
        ])
        tot = st.columns(2)
        tot[0].markdown(c.kpi("Total factura", d.dinero(total), "consulta + servicios", "receipt"), unsafe_allow_html=True)
        tot[1].markdown(c.kpi("Saldo pendiente", d.dinero(saldo), "por cobrar", "wallet", "warn"), unsafe_allow_html=True)

        if saldo > 0:
            with st.form("pago", border=False):
                c.section("Registrar pago")
                medios = [m["nombre"] for m in d.medios_pago() if m["activo"]]
                if medios:
                    medio = st.selectbox("Medio de pago", medios)
                    valor = st.number_input("Valor recibido", min_value=1, max_value=saldo, value=saldo, step=1000)
                    referencia = st.text_input("Referencia (opcional)")
                    if st.form_submit_button("Registrar pago", type="primary", use_container_width=True):
                        try:
                            d.registrar_pago(fac["id"], medio, float(valor), referencia or None)
                            st.success("Pago registrado.")
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))
                else:
                    st.info("No hay medios de pago activos.")

            deudas_actuales = {x["factura"] for x in d.deudas()}
            if fac["num"] not in deudas_actuales:
                with st.form("deuda", border=False):
                    c.section("Registrar saldo como deuda")
                    vencimiento = st.date_input("Fecha de vencimiento", value=d.HOY + timedelta(days=30))
                    if st.form_submit_button("Registrar deuda", use_container_width=True):
                        try:
                            d.registrar_deuda(fac["id"], saldo, vencimiento)
                            st.success("Deuda registrada con el saldo pendiente.")
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))
        else:
            st.success("La factura está pagada.")

st.write("")
with st.container(border=True):
    c.section("Últimas facturas")
    if not facturas:
        st.info("Todavía no hay facturas registradas.")
    for factura in facturas:
        paciente = d.paciente(factura["paciente_id"])
        total = factura["consulta"] - factura["descuento"] + factura["servicios"]
        st.markdown(
            c.row(
                factura["num"][-3:], f"{factura['num']} · {paciente['nombre']}",
                f"{factura['fecha']} · {factura['medio'] or 'sin pago'}",
                f'{c.state_pill(factura["estado"])}<br/><span class="sv-soft">{c.esc(d.dinero(total))}</span>',
            ),
            unsafe_allow_html=True,
        )
