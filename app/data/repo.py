"""Repositorio de datos: consultas SQL escritas a mano contra PostgreSQL.

Sin ORM y sin SQL generado: cada sentencia de este archivo esta escrita a mano y
usa parametros (`%s`) para los valores que vienen del usuario. Las vistas de
`sql/02_vistas.sql` calculan los atributos derivados (edad, duracion, totales,
vigencia); aqui solo se leen.

El contrato que respeta cada funcion esta descrito en `app/data/contrato.py`.
Las funciones puras (formato de dinero, fechas, calculo de copagos) no usan SQL.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from app.data import db

# ---------------------------------------------------------------- Utilidades
HOY = date.today()
AHORA = datetime.now()

DIAS_ES = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"]
CIUDADES = ["Tuluá", "Buga", "Cali", "Palmira", "Cartago", "Yumbo", "Sevilla", "Cerrito"]
ROLES = {
    "recepcionista": "Recepcionista",
    "administrador": "Administrador",
    "direccion": "Dirección",
}

# Duracion estandar de cada cita (minutos); el DDL no la almacena.
DURACION_TIPO = {"General": 30, "Especializada": 45, "Odontológica": 45, "Urgencias": 30}


def _hora_texto(valor) -> str:
    """TIME de PostgreSQL o texto -> 'HH:MM'."""
    if valor is None:
        return ""
    if isinstance(valor, (time, datetime)):
        return valor.strftime("%H:%M")
    return str(valor)[:5]


def _dia(fecha: date) -> str:
    """Nombre del dia en la forma que admite `horario_medico.dia_semana`."""
    return DIAS_ES[fecha.weekday()]


def dinero(valor: float) -> str:
    return "$" + f"{int(round(valor)):,}".replace(",", ".")


def fecha_es(d: date) -> str:
    dias = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
    meses = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
    return f"{dias[d.weekday()]} {d.day} {meses[d.month - 1]}"


def fecha_larga(d: date) -> str:
    dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    meses = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
             "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
    return f"{dias[d.weekday()]} {d.day} de {meses[d.month - 1]}"


def edad(nacimiento: date) -> int:
    hoy = date.today()
    return hoy.year - nacimiento.year - ((hoy.month, hoy.day) < (nacimiento.month, nacimiento.day))


def slots_del_dia(fecha: date, duracion: int = 20) -> list[str]:
    """Horarios de la jornada del centro (07:00 a 18:00). No requiere SQL."""
    salida: list[str] = []
    t = datetime.combine(fecha, time(7, 0))
    fin = datetime.combine(fecha, time(18, 0))
    while t < fin:
        salida.append(t.strftime("%H:%M"))
        t += timedelta(minutes=duracion)
    return salida


# ---------------------------------------------------------------- Autenticacion
def autenticar(usuario: str, clave: str) -> tuple[bool, str, dict | None]:
    """Valida usuario y contraseña.

    El rol se obtiene de `administrativo.nivel_acceso` (3FN: no se repite en la
    tabla de usuarios). La contraseña se compara con el hash almacenado usando
    `werkzeug.security.check_password_hash`; nunca se guarda ni se compara en
    texto plano.
    """
    from werkzeug.security import check_password_hash

    ok, _detalle = db.estado()
    if not ok:
        return False, "Sin conexión a la base de datos. Contacte al administrador.", None

    fila = db.consulta_uno(
        "SELECT u.id_usuario, u.username, u.password_hash, u.estado, "
        "       a.nivel_acceso, pd.nombre_completo "
        "FROM usuario_sistema u "
        "JOIN administrativo a ON a.id_personal = u.id_personal "
        "JOIN vw_personal_detalle pd ON pd.id_personal = u.id_personal "
        "WHERE u.username = %s",
        (usuario,),
    )
    if not fila or not check_password_hash(fila["password_hash"], clave):
        return False, "Usuario o contraseña incorrectos.", None
    if fila["estado"] != "activo":
        return False, "El usuario está inactivo. Contacte al administrador.", None

    return True, "", {
        "id": fila["id_usuario"],
        "usuario": fila["username"],
        "nombre": fila["nombre_completo"],
        "rol": ROLES.get(fila["nivel_acceso"], fila["nivel_acceso"].capitalize()),
    }


def usuarios() -> list[dict]:
    """Cuentas del sistema (sin contraseñas) para la pantalla de Usuarios."""
    filas = db.consulta(
        "SELECT u.id_usuario, u.username, u.estado, a.nivel_acceso, pd.nombre_completo "
        "FROM usuario_sistema u "
        "JOIN administrativo a ON a.id_personal = u.id_personal "
        "JOIN vw_personal_detalle pd ON pd.id_personal = u.id_personal "
        "ORDER BY u.username"
    )
    return [
        {
            "id": f["id_usuario"],
            "usuario": f["username"],
            "nombre": f["nombre_completo"],
            "rol": ROLES.get(f["nivel_acceso"], f["nivel_acceso"]),
            "activo": f["estado"] == "activo",
        }
        for f in filas
    ]


# ---------------------------------------------------------------- Catalogos
def especialidades() -> list[dict]:
    filas = db.consulta(
        "SELECT e.id_especialidad, e.nombre, e.descripcion, e.estado, "
        "       COUNT(me.id_medico) AS medicos "
        "FROM especialidad e "
        "LEFT JOIN medico_especialidad me ON me.id_especialidad = e.id_especialidad "
        "GROUP BY e.id_especialidad, e.nombre, e.descripcion, e.estado "
        "ORDER BY e.nombre"
    )
    return [
        {
            "id": f["id_especialidad"],
            "nombre": f["nombre"],
            "descripcion": f["descripcion"] or "",
            "medicos": f["medicos"],
            "activa": f["estado"] == "activo",
        }
        for f in filas
    ]


def tipos_consulta() -> list[dict]:
    filas = db.consulta(
        "SELECT id_consulta, nombre, costo_actual FROM tipo_consulta "
        "WHERE estado = 'activo' ORDER BY id_consulta"
    )
    return [
        {
            "id": f["id_consulta"],
            "tipo": f["nombre"],
            "costo": int(f["costo_actual"]),
            "duracion": DURACION_TIPO.get(f["nombre"], 30),
        }
        for f in filas
    ]


def aseguradoras() -> list[dict]:
    filas = db.consulta(
        "SELECT a.id_aseguradora, a.nit, a.razon_social, a.porcentaje_cobertura, a.estado, "
        "       (SELECT MIN(t.telefono_contacto) FROM aseguradora_telefono t "
        "         WHERE t.id_aseguradora = a.id_aseguradora) AS telefono "
        "FROM aseguradora a ORDER BY a.razon_social"
    )
    return [
        {
            "id": f["id_aseguradora"],
            "nit": f["nit"],
            "razon_social": f["razon_social"],
            "cobertura": int(f["porcentaje_cobertura"]),
            "telefono": f["telefono"] or "",
            "activa": f["estado"] == "activo",
        }
        for f in filas
    ]


def convenios() -> list[dict]:
    """Convenios con la vigencia calculada por la vista `vw_convenio_vigente`."""
    filas = db.consulta(
        "SELECT id_convenio, nit_empresa, razon_social_empresa, porcentaje_descuento, "
        "       beneficios, fecha_inicio, fecha_fin, vigente "
        "FROM vw_convenio_vigente ORDER BY razon_social_empresa"
    )
    return [
        {
            "id": f["id_convenio"],
            "empresa": f["razon_social_empresa"],
            "nit": f["nit_empresa"],
            "descuento": int(f["porcentaje_descuento"]),
            "beneficios": f["beneficios"],
            "inicio": f["fecha_inicio"],
            "fin": f["fecha_fin"],
            "vigente": f["vigente"],
        }
        for f in filas
    ]


def medios_pago() -> list[dict]:
    filas = db.consulta("SELECT id_medio_pago, nombre, estado FROM medio_pago ORDER BY nombre")
    return [
        {"id": f["id_medio_pago"], "nombre": f["nombre"], "activo": f["estado"] == "activo"}
        for f in filas
    ]


def categorias_servicio() -> list[str]:
    filas = db.consulta(
        "SELECT nombre FROM categoria_servicio WHERE estado = 'activo' ORDER BY nombre"
    )
    return [f["nombre"] for f in filas]


def servicios() -> list[dict]:
    filas = db.consulta(
        "SELECT sa.id_servicio, sa.nombre, sa.tarifa_actual, sa.estado, cs.nombre AS categoria "
        "FROM servicio_adicional sa "
        "JOIN categoria_servicio cs ON cs.id_categoria_servicio = sa.id_categoria_servicio "
        "ORDER BY cs.nombre, sa.nombre"
    )
    return [
        {
            "id": f["id_servicio"],
            "nombre": f["nombre"],
            "categoria": f["categoria"],
            "tarifa": int(f["tarifa_actual"]),
            "activo": f["estado"] == "activo",
        }
        for f in filas
    ]


# ---------------------------------------------------------------- Medicos
def _bloques_de(medico_id: int) -> list[tuple]:
    filas = db.consulta(
        "SELECT dia_semana, hora_inicio, hora_fin FROM horario_medico "
        "WHERE id_medico = %s AND estado = 'activo' "
        "ORDER BY nro_bloque",
        (medico_id,),
    )
    return [
        (f["dia_semana"].capitalize(), _hora_texto(f["hora_inicio"]), _hora_texto(f["hora_fin"]))
        for f in filas
    ]


def _medicos() -> list[dict]:
    filas = db.consulta(
        "SELECT pd.id_personal, pd.nombre_completo, pd.consultorio, pd.registro_medico, "
        "       pd.estado_laboral, "
        "       (SELECT MIN(e.nombre) FROM medico_especialidad me "
        "          JOIN especialidad e ON e.id_especialidad = me.id_especialidad "
        "         WHERE me.id_medico = pd.id_personal) AS especialidad "
        "FROM vw_personal_detalle pd "
        "WHERE pd.tipo_personal = 'medico' "
        "ORDER BY pd.nombre_completo"
    )
    return [
        {
            "id": f["id_personal"],
            "nombre": f["nombre_completo"],
            "especialidad": f["especialidad"] or "",
            "consultorio": f["consultorio"] or "",
            "registro": f["registro_medico"] or "",
            "activo": f["estado_laboral"] == "activo",
            "bloques": _bloques_de(f["id_personal"]),
        }
        for f in filas
    ]


def medico(mid: int) -> dict | None:
    return next((m for m in _medicos() if m["id"] == mid), None)


def disponibles(especialidad: str, fecha: date) -> list[dict]:
    """Médicos activos de la especialidad con un bloque de horario ese día."""
    filas = db.consulta(
        "SELECT pd.id_personal, pd.nombre_completo, pd.consultorio, "
        "       MIN(hm.hora_inicio) AS desde, MAX(hm.hora_fin) AS hasta "
        "FROM vw_personal_detalle pd "
        "JOIN horario_medico hm ON hm.id_medico = pd.id_personal AND hm.estado = 'activo' "
        "JOIN medico_especialidad me ON me.id_medico = pd.id_personal "
        "JOIN especialidad e ON e.id_especialidad = me.id_especialidad "
        "WHERE e.nombre = %s AND pd.estado_laboral = 'activo' AND hm.dia_semana = %s "
        "GROUP BY pd.id_personal, pd.nombre_completo, pd.consultorio "
        "ORDER BY pd.nombre_completo",
        (especialidad, _dia(fecha)),
    )
    return [
        {
            "id": f["id_personal"],
            "nombre": f["nombre_completo"],
            "consultorio": f["consultorio"] or "",
            "bloques": [(_dia(fecha).capitalize(), _hora_texto(f["desde"]), _hora_texto(f["hasta"]))],
        }
        for f in filas
    ]


# ---------------------------------------------------------------- Pacientes
def _pacientes_detalle() -> list[dict]:
    """Pacientes de `vw_paciente_detalle` con su cobertura (afiliado, convenio o particular)."""
    filas = db.consulta(
        "SELECT vd.id_paciente, vd.tipo_documento, vd.numero_documento, vd.nombre_completo, "
        "       vd.nacimiento, vd.sexo, vd.correo, pa.municipio, vd.categoria, vd.id_codeudor, "
        "       af.numero_afiliacion, af.regimen, af.tipo_afiliacion, "
        "       ase.razon_social AS aseguradora, ase.valor_copago, "
        "       ec.razon_social_empresa AS convenio, pc.codigo_empleado "
        "FROM vw_paciente_detalle vd "
        "JOIN paciente pa ON pa.id_paciente = vd.id_paciente "
        "LEFT JOIN afiliado af ON af.id_paciente = vd.id_paciente "
        "LEFT JOIN aseguradora ase ON ase.id_aseguradora = af.id_aseguradora "
        "LEFT JOIN paciente_convenio pc ON pc.id_paciente = vd.id_paciente "
        "LEFT JOIN convenio cv ON cv.id_convenio = pc.id_convenio "
        "LEFT JOIN empresa_convenio ec ON ec.nit_empresa = cv.nit_empresa "
        "ORDER BY vd.nombre_completo"
    )
    telefonos = db.consulta("SELECT id_paciente, telefono FROM paciente_telefono ORDER BY telefono")
    por_paciente: dict[int, list[str]] = {}
    for t in telefonos:
        por_paciente.setdefault(t["id_paciente"], []).append(t["telefono"])

    categoria = {"afiliado": "Afiliado", "particular": "Particular", "convenio": "Convenio"}
    salida = []
    for f in filas:
        salida.append({
            "id": f["id_paciente"],
            "tipo_doc": f["tipo_documento"],
            "documento": f["numero_documento"],
            "nombre": f["nombre_completo"],
            "nacimiento": f["nacimiento"],
            "genero": {"M": "Masculino", "F": "Femenino", "O": "Otro"}.get(f["sexo"], f["sexo"]),
            "categoria": categoria.get(f["categoria"], "Particular"),
            "aseguradora": f["aseguradora"],
            "afiliacion": f["numero_afiliacion"],
            "regimen": (f["regimen"] or "").capitalize(),
            "tipo_afiliacion": (f["tipo_afiliacion"] or "").capitalize(),
            "copago": int(f["valor_copago"]) if f["valor_copago"] is not None else 0,
            "convenio": f["convenio"],
            "codigo_empleado": f["codigo_empleado"],
            "telefonos": por_paciente.get(f["id_paciente"], []),
            "email": f["correo"],
            "ciudad": f["municipio"] or "",
            "codeudores": [],
        })

    # Codeudores: pacientes cuyo `id_codeudor` apunta al titular de la deuda.
    for f in filas:
        if f["id_codeudor"]:
            titular = next((p for p in salida if p["id"] == f["id_codeudor"]), None)
            if titular:
                titular["codeudores"].append(f["id_paciente"])
    return salida


def pacientes(filtro: str = "") -> list[dict]:
    """Pacientes cuyo documento o nombre coincide con el filtro (vacío: todos)."""
    if not filtro.strip():
        return _pacientes_detalle()
    texto = filtro.strip()
    patron = "%" + texto.replace(".", "").replace(" ", "").upper() + "%"
    filas = db.consulta(
        "SELECT id_paciente, nombre_completo, numero_documento, categoria, nacimiento "
        "FROM vw_paciente_detalle "
        "WHERE UPPER(REPLACE(REPLACE(numero_documento, '.', ''), ' ', '')) LIKE %s "
        "   OR UPPER(nombre_completo) LIKE %s "
        "ORDER BY nombre_completo",
        (patron, "%" + texto.upper() + "%"),
    )
    return [
        {
            "id": f["id_paciente"],
            "nombre": f["nombre_completo"],
            "documento": f["numero_documento"],
            "categoria": f["categoria"].capitalize(),
            "nacimiento": f["nacimiento"],
        }
        for f in filas
    ]


def paciente(pid: int) -> dict | None:
    return next((p for p in _pacientes_detalle() if p["id"] == pid), None)


def paciente_por_doc(documento: str) -> dict | None:
    """Busca por documento exacto, ignorando puntos y espacios."""
    limpio = (documento or "").replace(".", "").replace(" ", "")
    if not limpio:
        return None
    fila = db.consulta_uno(
        "SELECT id_paciente FROM vw_paciente_detalle "
        "WHERE REPLACE(REPLACE(numero_documento, '.', ''), ' ', '') = %s",
        (limpio,),
    )
    return paciente(fila["id_paciente"]) if fila else None


# ---------------------------------------------------------------- Convenios y costos
def convenio(empresa: str) -> dict | None:
    return next((c for c in convenios() if c["empresa"] == empresa), None)


def convenio_vigente(c: dict) -> bool:
    """Vigencia calculada por la vista `vw_convenio_vigente`."""
    if not c:
        return False
    if "vigente" in c:
        return bool(c["vigente"])
    return c["inicio"] <= date.today() <= c["fin"]


def costo_tipo(tipo: str) -> int:
    """Tarifa vigente de un tipo de consulta (`tipo_consulta.costo_actual`)."""
    fila = db.consulta_uno(
        "SELECT costo_actual FROM tipo_consulta WHERE nombre = %s AND estado = 'activo'",
        (tipo,),
    )
    return int(fila["costo_actual"]) if fila else 0


def calcular_costo(p: dict, tipo: str) -> dict:
    """Base, descuento y total según la categoría del paciente (sin SQL)."""
    base = costo_tipo(tipo)
    descuento = 0
    detalle = "Sin descuento"
    if p.get("categoria") == "Convenio":
        c = convenio(p.get("convenio") or "")
        if c and convenio_vigente(c):
            descuento = round(base * c["descuento"] / 100)
            detalle = f"Convenio {c['empresa']} ({c['descuento']}%)"
        else:
            detalle = "Convenio vencido: sin descuento"
    elif p.get("categoria") == "Afiliado":
        copago = p.get("copago", 0)
        descuento = max(0, base - copago)
        detalle = f"Copago {dinero(copago)}"
    return {"base": base, "descuento": descuento, "total": base - descuento, "detalle": detalle}
# ---------------------------------------------------------------- Atenciones
def _citas_desde(desde: date, hasta: date, solo_citas: bool = True) -> list[dict]:
    """Atenciones del rango leidas de `vw_agenda_del_dia` (ya trae paciente y medico)."""
    filtro = "AND ag.tipo_atencion = 'cita' " if solo_citas else ""
    filas = db.consulta(
        "SELECT ag.id_atencion, ag.fecha_atencion, ag.hora_inicio, ag.hora_fin, "
        "       ag.motivo_consulta, ag.estado_atencion, ag.canal_agendamiento, "
        "       ag.tipo_consulta, ag.especialidad, ag.nombre_medico, ag.id_paciente, ag.id_medico, "
        "       ag.nombre_paciente, ag.numero_documento "
        "FROM vw_agenda_del_dia ag "
        "WHERE ag.fecha_atencion BETWEEN %s AND %s " + filtro +
        "ORDER BY ag.fecha_atencion, ag.hora_inicio",
        (desde, hasta),
    )
    salida = []
    for f in filas:
        estado = f["estado_atencion"].lower()
        salida.append({
            "id": f["id_atencion"],
            "fecha": f["fecha_atencion"],
            "hora": _hora_texto(f["hora_inicio"]),
            "paciente_id": f["id_paciente"],
            "paciente": f["nombre_paciente"],
            "documento": f["numero_documento"],
            "medico_id": f["id_medico"],
            "medico": f["nombre_medico"],
            "tipo": f["tipo_consulta"],
            "especialidad": f["especialidad"] or "",
            "estado": "por llegar" if estado == "programada" else estado,
            "canal": (f["canal_agendamiento"] or "").capitalize(),
            "llegada": _hora_texto(f["hora_inicio"]) if f["hora_fin"] else "",
            "motivo": f["motivo_consulta"] or "",
        })
    return salida


def citas_hoy() -> list[dict]:
    # La agenda del día incluye las citas y los turnos sin cita.
    return _citas_desde(HOY, HOY, solo_citas=False)


def citas_semana() -> list[dict]:
    """Citas de hoy a los próximos 7 días, las más cercanas primero."""
    return _citas_desde(HOY, HOY + timedelta(days=7))


def historial_paciente(pid: int) -> list[dict]:
    """Atenciones de un paciente (citas y turnos), la más reciente primero."""
    filas = db.consulta(
        "SELECT ad.id_atencion, ad.fecha_atencion, ad.hora_inicio, ad.estado_atencion, "
        "       ad.tipo_consulta, ad.nombre_medico, ad.id_medico, ad.prioridad "
        "FROM vw_atencion_detalle ad "
        "WHERE ad.id_paciente = %s "
        "ORDER BY ad.fecha_atencion DESC, ad.hora_inicio DESC",
        (pid,),
    )
    return [
        {
            "id": f["id_atencion"],
            "fecha": f["fecha_atencion"],
            "hora": _hora_texto(f["hora_inicio"]),
            "tipo": f["tipo_consulta"],
            "medico": f["nombre_medico"],
            "medico_id": f["id_medico"],
            "estado": f["estado_atencion"].lower(),
            "prioridad": (f["prioridad"] or "normal").capitalize(),
        }
        for f in filas
    ]


def turnos() -> list[dict]:
    """Cola de espera: turnos sin cita del día de hoy."""
    filas = db.consulta(
        "SELECT tu.id_atencion, tu.numero_turno, tu.prioridad, tu.hora_llegada, "
        "       ad.estado_atencion, ad.id_paciente "
        "FROM turno tu "
        "JOIN vw_atencion_detalle ad ON ad.id_atencion = tu.id_atencion "
        "WHERE ad.fecha_atencion = %s "
        "ORDER BY tu.prioridad DESC, tu.numero_turno",
        (HOY,),
    )
    return [
        {
            "id": f["id_atencion"],
            "num": f["numero_turno"],
            "paciente_id": f["id_paciente"],
            "prioridad": "Alta" if f["prioridad"] == "urgente" else "Normal",
            "estado": f["estado_atencion"].lower(),
            "hora": _hora_texto(f["hora_llegada"]),
        }
        for f in filas
    ]


# ---------------------------------------------------------------- Facturacion
def cargos(desde: date | None = None) -> list[dict]:
    """Cargos de servicios adicionales de los últimos 30 días (por defecto)."""
    filas = db.consulta(
        "SELECT numero_cargo, id_atencion, nombre_servicio, categoria_servicio, cantidad, "
        "       valor_unitario, fecha_cargo "
        "FROM vw_cargo_servicio_detalle "
        "WHERE fecha_cargo >= %s "
        "ORDER BY fecha_cargo DESC, numero_cargo DESC",
        (desde or HOY - timedelta(days=30),),
    )
    return [
        {
            "id": f["numero_cargo"],
            "cita_id": f["id_atencion"],
            "servicio": f["nombre_servicio"],
            "categoria": f["categoria_servicio"],
            "cantidad": f["cantidad"],
            "unitario": int(f["valor_unitario"]),
            "fecha": fecha_es(f["fecha_cargo"]),
        }
        for f in filas
    ]


def facturas() -> list[dict]:
    """Facturas con su paciente, los cargos de la atención y lo pagado."""
    filas = db.consulta(
        "SELECT fv.numero_factura, fv.fecha_emision, fv.valor_consulta, fv.valor_descuento, "
        "       fv.total_servicios, fv.estado_pago, fv.id_atencion, am.id_paciente, "
        "       (SELECT STRING_AGG(DISTINCT mp.nombre, ', ') FROM pago p "
        "          JOIN medio_pago mp ON mp.id_medio_pago = p.id_medio_pago "
        "         WHERE p.numero_factura = fv.numero_factura) AS medio, "
        "       (SELECT COALESCE(SUM(p.valor_pagado), 0) FROM pago p "
        "         WHERE p.numero_factura = fv.numero_factura) AS pagado "
        "FROM vw_factura_detalle fv "
        "JOIN atencion_medica am ON am.id_atencion = fv.id_atencion "
        "ORDER BY fv.fecha_emision DESC, fv.numero_factura DESC"
    )
    cargos_por_atencion: dict[int, list[int]] = {}
    for x in cargos():
        cargos_por_atencion.setdefault(x["cita_id"], []).append(x["id"])
    return [
        {
            "num": f"FAC-{f['numero_factura']:05d}",
            "id": f["numero_factura"],
            "paciente_id": f["id_paciente"],
            "fecha": fecha_es(f["fecha_emision"]),
            "consulta": int(f["valor_consulta"]),
            "descuento": int(f["valor_descuento"]),
            "servicios": int(f["total_servicios"]),
            "estado": f["estado_pago"],
            "medio": f["medio"],
            "cargos": cargos_por_atencion.get(f["id_atencion"], []),
            "pagado": int(f["pagado"]),
        }
        for f in filas
    ]


def deudas() -> list[dict]:
    """Deudas con factura, paciente y los codeudores registrados a su titular."""
    filas = db.consulta(
        "SELECT d.id_deuda, d.monto_inicial, d.saldo_pendiente, d.fecha_registro, "
        "       d.fecha_vencimiento, f.numero_factura, am.id_paciente "
        "FROM deuda d "
        "JOIN factura f ON f.numero_factura = d.numero_factura "
        "JOIN atencion_medica am ON am.id_atencion = f.id_atencion "
        "ORDER BY d.fecha_vencimiento"
    )
    codeudores = db.consulta(
        "SELECT id_codeudor, id_paciente FROM paciente WHERE id_codeudor IS NOT NULL"
    )
    por_titular: dict[int, list[int]] = {}
    for row in codeudores:
        por_titular.setdefault(row["id_codeudor"], []).append(row["id_paciente"])
    return [
        {
            "id": f["id_deuda"],
            "paciente_id": f["id_paciente"],
            "factura": f"FAC-{f['numero_factura']:05d}",
            "inicial": int(f["monto_inicial"]),
            "saldo": int(f["saldo_pendiente"]),
            "registro": f["fecha_registro"],
            "vence": f["fecha_vencimiento"],
            "codeudores": por_titular.get(f["id_paciente"], []),
        }
        for f in filas
    ]


# ---------------------------------------------------------------- Personal
def personal() -> list[dict]:
    filas = db.consulta(
        "SELECT pd.id_personal, pd.tipo_documento, pd.numero_documento, pd.nombre_completo, "
        "       pd.tipo_personal, pd.cargo, pd.nivel_acceso, pd.fecha_ingreso, "
        "       sup.nombre_completo AS supervisor, "
        "       (SELECT STRING_AGG(e.nombre, ', ' ORDER BY e.nombre) "
        "          FROM medico_especialidad me "
        "          JOIN especialidad e ON e.id_especialidad = me.id_especialidad "
        "         WHERE me.id_medico = pd.id_personal) AS especialidades "
        "FROM vw_personal_detalle pd "
        "LEFT JOIN vw_personal_detalle sup ON sup.id_personal = pd.id_supervisor "
        "ORDER BY pd.tipo_personal, pd.nombre_completo"
    )
    return [
        {
            "id": f["id_personal"],
            "documento": f"{f['tipo_documento']} {f['numero_documento']}",
            "nombre": f["nombre_completo"],
            "tipo": "Médico" if f["tipo_personal"] == "medico" else "Administrativo",
            "cargo": f["cargo"] or (f["especialidades"] or "Médico"),
            "ingreso": f["fecha_ingreso"],
            "supervisor": f["supervisor"] or "—",
            "nivel": ROLES.get(f["nivel_acceso"] or "", "—"),
            "especialidades": f["especialidades"] or "",
        }
        for f in filas
    ]


def horarios() -> list[dict]:
    """Bloques de horario de cada médico, con sus horas calculadas por la vista."""
    filas = db.consulta(
        "SELECT id_horario, id_medico, nombre_medico, consultorio, nro_bloque, dia_semana, "
        "       hora_inicio, hora_fin, horas_bloque, estado "
        "FROM vw_horario_medico ORDER BY nombre_medico, nro_bloque"
    )
    return [
        {
            "id": f["id_horario"],
            "medico_id": f["id_medico"],
            "medico": f["nombre_medico"],
            "consultorio": f["consultorio"],
            "bloque": f["nro_bloque"],
            "dia": f["dia_semana"].capitalize(),
            "desde": _hora_texto(f["hora_inicio"]),
            "hasta": _hora_texto(f["hora_fin"]),
            "horas": float(f["horas_bloque"]),
            "activo": f["estado"] == "activo",
        }
        for f in filas
    ]


# ---------------------------------------------------------------- Metricas de direccion
MESES_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
            "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def ingresos_mensuales(anio: int | None = None) -> list[tuple]:
    """Por mes: (mes, numero de cargos, facturado en servicios, recaudado por facturas).

    El facturado son los cargos de servicios adicionales; el recaudado, los pagos
    recibidos en el mes (ambos van separados por mes en sus propias tablas).
    """
    anio = anio or HOY.year
    facturado = db.consulta(
        "SELECT EXTRACT(MONTH FROM cs.fecha_cargo)::INTEGER AS mes, "
        "       COUNT(*) AS cargos, COALESCE(SUM(cs.cantidad * cs.valor_unitario), 0) AS total "
        "FROM cargo_servicio cs "
        "WHERE EXTRACT(YEAR FROM cs.fecha_cargo) = %s "
        "GROUP BY EXTRACT(MONTH FROM cs.fecha_cargo)",
        (anio,),
    )
    recaudado = db.consulta(
        "SELECT EXTRACT(MONTH FROM p.fecha_pago)::INTEGER AS mes, "
        "       COALESCE(SUM(p.valor_pagado), 0) AS total "
        "FROM pago p "
        "WHERE EXTRACT(YEAR FROM p.fecha_pago) = %s "
        "GROUP BY EXTRACT(MONTH FROM p.fecha_pago)",
        (anio,),
    )
    fact = {f["mes"]: (f["cargos"], int(f["total"])) for f in facturado}
    rec = {r["mes"]: int(r["total"]) for r in recaudado}
    meses = sorted(set(fact) | set(rec))
    return [(MESES_ES[m - 1].capitalize(), fact.get(m, (0, 0))[0], fact.get(m, (0, 0))[1], rec.get(m, 0))
            for m in meses]


def _bloques_minutos(medico_id: int) -> list[tuple[str, float]]:
    """(dia_semana, minutos) de cada bloque activo del medico."""
    filas = db.consulta(
        "SELECT dia_semana, EXTRACT(EPOCH FROM (hora_fin - hora_inicio)) / 60.0 AS minutos "
        "FROM horario_medico WHERE id_medico = %s AND estado = 'activo'",
        (medico_id,),
    )
    return [(f["dia_semana"], float(f["minutos"])) for f in filas]


def ocupacion(desde: date | None = None, hasta: date | None = None) -> list[tuple]:
    """Por médico: (nombre, especialidad, % ocupación o None sin horario, atendidas).

    Cupos = para cada día del rango en que el médico tiene bloque, los minutos del
    bloque / 30; el porcentaje es atenciones finalizadas sobre ese total.
    """
    desde = desde or HOY.replace(day=1)
    hasta = hasta or HOY
    filas = db.consulta(
        "SELECT pd.id_personal, pd.nombre_completo, "
        "       (SELECT MIN(e.nombre) FROM medico_especialidad me "
        "          JOIN especialidad e ON e.id_especialidad = me.id_especialidad "
        "         WHERE me.id_medico = pd.id_personal) AS especialidad, "
        "       (SELECT COUNT(*) FROM atencion_medica am "
        "          JOIN estado_atencion ea ON ea.id_estado = am.id_estado "
        "         WHERE am.id_medico = pd.id_personal AND ea.nombre = 'finalizada' "
        "           AND am.fecha_atencion BETWEEN %s AND %s) AS atendidas "
        "FROM vw_personal_detalle pd "
        "WHERE pd.tipo_personal = 'medico' "
        "ORDER BY pd.nombre_completo",
        (desde, hasta),
    )
    dias_rango = [desde + timedelta(days=i) for i in range((hasta - desde).days + 1)]
    salida = []
    for f in filas:
        bloques = _bloques_minutos(f["id_personal"])
        if not bloques:
            salida.append((f["nombre_completo"], f["especialidad"] or "", None, f["atendidas"]))
            continue
        # Minutos de consulta que ofrece en el rango (solo los días que atiende).
        minutos = sum(minutos for dia, minutos in bloques for d in dias_rango if _dia(d) == dia)
        cupos = max(int(round(minutos / 30)), 1)
        porcentaje = round(f["atendidas"] / cupos * 100)
        salida.append((f["nombre_completo"], f["especialidad"] or "", min(porcentaje, 100), f["atendidas"]))
    return salida


def servicios_solicitados() -> list[tuple]:
    """Por servicio: (nombre, categoría, cantidad de cargos), los más pedidos primero."""
    filas = db.consulta(
        "SELECT sa.nombre, cs.nombre AS categoria, COALESCE(SUM(cg.cantidad), 0) AS cantidad "
        "FROM servicio_adicional sa "
        "JOIN categoria_servicio cs ON cs.id_categoria_servicio = sa.id_categoria_servicio "
        "LEFT JOIN cargo_servicio cg ON cg.id_servicio = sa.id_servicio "
        "GROUP BY sa.nombre, cs.nombre "
        "ORDER BY cantidad DESC, sa.nombre"
    )
    return [(f["nombre"], f["categoria"], f["cantidad"]) for f in filas]


def cancelaciones(desde: date | None = None, hasta: date | None = None) -> list[tuple]:
    """Por especialidad: (especialidad, agendadas, canceladas) en el rango."""
    desde = desde or HOY - timedelta(days=30)
    hasta = hasta or HOY
    filas = db.consulta(
        "SELECT COALESCE(ad.especialidad, 'Sin especialidad') AS grupo, "
        "       COUNT(*) AS agendadas, "
        "       COUNT(*) FILTER (WHERE ad.estado_atencion = 'cancelada') AS canceladas "
        "FROM vw_atencion_detalle ad "
        "WHERE ad.fecha_atencion BETWEEN %s AND %s "
        "GROUP BY ad.especialidad "
        "ORDER BY ad.especialidad",
        (desde, hasta),
    )
    return [(f["grupo"], f["agendadas"], f["canceladas"]) for f in filas]


def motivos_cancelacion(desde: date | None = None, hasta: date | None = None) -> list[tuple]:
    """(motivo, cantidad) de las atenciones canceladas en el rango."""
    desde = desde or HOY - timedelta(days=30)
    hasta = hasta or HOY
    filas = db.consulta(
        "SELECT COALESCE(ad.motivo_cancelacion, 'Sin motivo registrado') AS motivo, "
        "       COUNT(*) AS cantidad "
        "FROM vw_atencion_detalle ad "
        "WHERE ad.estado_atencion = 'cancelada' "
        "  AND ad.fecha_atencion BETWEEN %s AND %s "
        "GROUP BY ad.motivo_cancelacion "
        "ORDER BY cantidad DESC",
        (desde, hasta),
    )
    return [(f["motivo"], f["cantidad"]) for f in filas]


def conectada() -> bool:
    """True si la base de datos responde."""
    return db.estado()[0]
