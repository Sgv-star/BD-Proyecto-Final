"""Registrar, buscar y consultar pacientes (historia 4)."""

from datetime import date

import streamlit as st

from app import auth
from app.data import repo
from app.ui.layout import datos_pendientes

d = datos_pendientes(repo)
from app.ui import components as c
from app.ui.layout import aviso_sin_datos, guard

aviso_sin_datos()
guard("Recepcionista")

c.page_header("Pacientes", "Busque por documento o registre un paciente nuevo", "Recepción")

tab_buscar, tab_registrar = st.tabs(["Buscar / consultar", "Registrar paciente"])

# ---------------------------------------------------------------- Buscar
with tab_buscar:
    col_buscar, col_lista = st.columns([1, 1.25], gap="large")
    with col_buscar, st.container(border=True):
        c.section("Búsqueda")
        doc = st.text_input("Número de documento", placeholder="1.112.345.678")
        found = d.paciente_por_doc(doc) if doc else None
        if doc and not found:
            st.warning("Paciente no registrado.")
        else:
            st.markdown('<div class="sv-soft">Ejemplos: 1.112.345.678 · 16.789.012 · 94.321.876</div>',
                        unsafe_allow_html=True)

    with col_lista, st.container(border=True):
        c.section("Pacientes recientes", f"{len(d._pacientes_detalle())} registros")
        filas = []
        for p in d._pacientes_detalle():
            filas.append(c.row(
                c.avatar_initials(p["nombre"]), p["nombre"],
                f"{p['tipo_doc']} {p['documento']} · {d.edad(p['nacimiento'])} años",
                c.pills([(p["categoria"], "info")]),
            ))
        c.rows(filas)

    if found:
        st.write("")
        with st.container(border=True):
            head = st.columns([2, 1, 1])
            head[0].markdown(f"### {c.esc(found['nombre'])}")
            head[1].markdown(c.pills([(found["categoria"], "ok")]), unsafe_allow_html=True)
            head[2].markdown(c.pills([("Activo", "ok")]), unsafe_allow_html=True)
            info = st.columns(4)
            info[0].markdown(c.kpi("Edad", f"{d.edad(found['nacimiento'])} años", d.fecha_es(found["nacimiento"]), "patient"), unsafe_allow_html=True)
            info[1].markdown(c.kpi("Documento", found["documento"], found["tipo_doc"], "list"), unsafe_allow_html=True)
            info[2].markdown(c.kpi("Ciudad", found["ciudad"], "procedencia", "home"), unsafe_allow_html=True)
            primer_tel = found["telefonos"][0] if found["telefonos"] else "Sin teléfono"
            info[3].markdown(c.kpi("Teléfonos", str(len(found["telefonos"])), primer_tel, "phone"), unsafe_allow_html=True)

            st.write("")
            det = st.columns(2)
            with det[0]:
                c.section("Cobertura")
                if found["categoria"] == "Afiliado":
                    c.rows([
                        c.row("🏥", found["aseguradora"], f"Afiliación {found['afiliacion']}", ""),
                        c.row("📄", found["regimen"], f"Tipo: {found['tipo_afiliacion']}", ""),
                    ])
                elif found["categoria"] == "Convenio":
                    conv = d.convenio(found["convenio"])
                    vig = "Vigente" if conv and d.convenio_vigente(conv) else "Vencido"
                    c.rows([
                        c.row("🤝", found["convenio"], f"Código empleado {found['codigo_empleado']}",
                              c.state_pill(vig)),
                    ])
                else:
                    c.note("Paciente particular: paga el valor total de la consulta.")
            with det[1]:
                c.section("Contacto")
                c.rows([c.row("📞", t, "Teléfono", "") for t in found["telefonos"]]
                       + ([c.row("✉️", found["email"], "Correo", "")] if found["email"] else []))

# ---------------------------------------------------------------- Registrar
# ---------------------------------------------------------------- Registrar
with tab_registrar:
    with st.container(border=True):
        c.section("Nuevo paciente")
        if msg_ok := st.session_state.pop("paciente_registrado_msg", None):
            st.success(msg_ok)

        categoria = st.selectbox("Categoría", ["Particular", "Afiliado", "Convenio"])

        with st.form("nuevo_paciente", border=False):
            f1, f2, f3 = st.columns(3)
            tipo_doc = f1.selectbox("Tipo de documento", ["CC", "CE", "TI", "PA", "RC"])
            num_doc = f2.text_input("Número de documento", placeholder="Obligatorio y único")
            genero = f3.selectbox("Género", ["Femenino", "Masculino", "Otro"])
            nombre = st.text_input("Nombre completo", placeholder="Nombres y apellidos")
            g1, g2 = st.columns(2)
            nacimiento = g1.date_input("Fecha de nacimiento", value=date(1990, 1, 1), max_value=d.HOY)
            ciudad = g2.selectbox("Ciudad", d.CIUDADES)
            email = st.text_input("Correo electrónico (opcional)")
            telefonos = st.text_input("Teléfonos", placeholder="Separe varios con coma (ej. 3101234567, 3207654321)")

            aseguradora = afiliacion = regimen = tipo_afiliacion = None
            copago = 0
            convenio = codigo_empleado = None

            if categoria == "Afiliado":
                st.markdown('<div class="sv-eyebrow" style="margin-top:.6rem">Datos de afiliación</div>',
                            unsafe_allow_html=True)
                a1, a2, a3, a4 = st.columns(4)
                aseguradora = a1.selectbox("Aseguradora", [x["razon_social"] for x in d.aseguradoras() if x["activa"]])
                afiliacion = a2.text_input("Número de afiliación")
                regimen = a3.selectbox("Régimen", ["Contributivo", "Subsidiado", "Especial"])
                tipo_afiliacion = a4.selectbox("Tipo de afiliación", ["Cotizante", "Beneficiario"])
                copago = st.number_input("Valor de copago", min_value=0, step=1000, value=12000)
            elif categoria == "Convenio":
                st.markdown('<div class="sv-eyebrow" style="margin-top:.6rem">Datos del convenio</div>',
                            unsafe_allow_html=True)
                v1, v2 = st.columns(2)
                convenio = v1.selectbox("Convenio", [x["empresa"] for x in d.convenios()])
                codigo_empleado = v2.text_input("Código de empleado")

            if st.form_submit_button("Guardar paciente", type="primary", use_container_width=True):
                if not num_doc.strip() or not nombre.strip():
                    st.error("Tipo y número de documento y nombre completo son obligatorios.")
                elif d.paciente_por_doc(num_doc):
                    st.error("Ya existe un paciente con ese documento.")
                else:
                    try:
                        telefonos_lista = [t.strip() for t in (telefonos or "").split(",") if t.strip()]
                        kwargs = dict(
                            tipo_doc=tipo_doc, numero_documento=num_doc.strip(), nombre=nombre.strip(),
                            nacimiento=nacimiento, genero=genero, ciudad=ciudad,
                            categoria=categoria, email=email.strip() or None, telefonos=telefonos_lista,
                        )
                        if categoria == "Afiliado":
                            kwargs.update(
                                numero_afiliacion=afiliacion.strip(),
                                tipo_afiliacion=tipo_afiliacion.lower(),
                                regimen=regimen.lower(),
                                id_aseguradora=next(a["id"] for a in d.aseguradoras() if a["razon_social"] == aseguradora),
                                copago=int(copago),
                            )
                        elif categoria == "Convenio":
                            kwargs.update(
                                codigo_empleado=codigo_empleado.strip(),
                                id_convenio=next(c["id"] for c in d.convenios() if c["empresa"] == convenio),
                            )
                        pid = d.registrar_paciente(**kwargs)
                        st.session_state["paciente_registrado_msg"] = f"Paciente registrado correctamente (ID {pid})."
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))
                    except StopIteration:
                        st.error("No se encontró la referencia seleccionada (aseguradora/convenio).")