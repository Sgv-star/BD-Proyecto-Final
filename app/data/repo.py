"""Repositorio de datos del Centro Médico «Salud Vital».

Estado: las consultas se integraron desde `consultas completas/repo_respaldo_consultas.py`.
El contrato de retorno de cada función se describe en `app/data/contrato.py`.

Ayudantes disponibles de `app.data.db`:

- `db.consulta(sql, params)`      -> list[dict]  para un SELECT
- `db.consulta_uno(sql, params)`  -> dict | None para un SELECT de una fila
- `db.ejecutar(sql, params)`      -> int         filas afectadas en INSERT/UPDATE/DELETE
- `db.conexion()`                 -> contexto con cursor para transacciones
- `db.estado()`                   -> (conectada, detalle)

Reglas de la guía que se aplican a todo lo que se escriba aquí:

1. SQL a mano, sin ORM y sin generadores automáticos.
2. Valores del usuario siempre como parámetros `%s`, nunca concatenados.
3. Las vistas de `sql/02_vistas.sql` ya calculan los derivados (edad, horas del
   bloque, totales de factura, vigencia del convenio): léalos de la vista en vez
   de repetir el cálculo.

"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from app.data import db

from werkzeug.security import check_password_hash, generate_password_hash

# ---------------------------------------------------------------- Utilidades
HOY = date.today()
AHORA = datetime.now()

DIAS_ES = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"]
DIAS_ES_VISIBLE = {"miercoles": "miércoles", "sabado": "sábado"}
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


def _dia_visible(dia: str) -> str:
    """Capitaliza el día con tildes para mostrarlo en la interfaz."""
    return DIAS_ES_VISIBLE.get(dia, dia).capitalize()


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
    """Cuentas del sistema (sin contrase\u00f1as) para la pantalla de Usuarios.

    Claves: {id, usuario, nombre, rol, activo}.
    """
    sql = """
        SELECT
            u.id_usuario,
            u.username,
            u.estado,
            a.nivel_acceso,
            p.nombre_completo
        FROM usuario_sistema u
        JOIN administrativo a ON a.id_personal = u.id_personal
        JOIN vw_personal_detalle p ON p.id_personal = u.id_personal
        ORDER BY u.username
    """
    filas = db.consulta(sql)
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
        "SELECT a.id_aseguradora, a.nit, a.razon_social, a.porcentaje_cobertura, "
        "       a.valor_copago, a.estado, "
        "       (SELECT ARRAY_AGG(t.telefono_contacto ORDER BY t.telefono_contacto) "
        "          FROM aseguradora_telefono t "
        "         WHERE t.id_aseguradora = a.id_aseguradora) AS telefonos "
        "FROM aseguradora a ORDER BY a.razon_social"
    )
    return [
        {
            "id": f["id_aseguradora"],
            "nit": f["nit"],
            "razon_social": f["razon_social"],
            "cobertura": int(f["porcentaje_cobertura"]),
            "copago": int(f["valor_copago"]),
            "telefonos": list(f["telefonos"] or []),
            "telefono": f["telefonos"][0] if f["telefonos"] else "",
            "activa": f["estado"] == "activo",
        }
        for f in filas
    ]


def convenios() -> list[dict]:
    """Convenios con la vigencia calculada por la vista `vw_convenio_vigente`."""
    filas = db.consulta(
        "SELECT id_convenio, nit_empresa, razon_social_empresa, porcentaje_descuento, "
        "       beneficios, fecha_inicio, fecha_fin, estado, vigente "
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
            "estado": f["estado"],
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
        "SELECT sa.id_servicio, sa.nombre, sa.descripcion, sa.tarifa_actual, sa.estado, "
        "       cs.nombre AS categoria "
        "FROM servicio_adicional sa "
        "JOIN categoria_servicio cs ON cs.id_categoria_servicio = sa.id_categoria_servicio "
        "ORDER BY cs.nombre, sa.nombre"
    )
    return [
        {
            "id": f["id_servicio"],
            "nombre": f["nombre"],
            "descripcion": f["descripcion"] or "",
            "categoria": f["categoria"],
            "tarifa": int(f["tarifa_actual"]),
            "activo": f["estado"] == "activo",
        }
        for f in filas
    ]


# ---------------------------------------------------------------- Medicos
def _bloques_de(medico_id: int) -> list[tuple]:
    """Bloques activos del médico: [(dia, 'HH:MM', 'HH:MM'), ...]."""
    sql = """
          SELECT dia_semana, hora_inicio, hora_fin
          FROM horario_medico
          WHERE id_medico = %s AND estado = 'activo'
          ORDER BY
              ARRAY_POSITION(
                      ARRAY['lunes','martes','miercoles','jueves','viernes','sabado','domingo'],
                      dia_semana
              ),
              hora_inicio \
          """
    filas = db.consulta(sql, (medico_id,))
    return [
        (_dia_visible(f["dia_semana"]), _hora_texto(f["hora_inicio"]), _hora_texto(f["hora_fin"]))
        for f in filas
    ]


def _medicos() -> list[dict]:
    """Claves: {id, nombre, especialidad, consultorio, registro, activo, bloques}."""
    sql = """
          SELECT
              p.id_personal,
              p.nombre_completo,
              p.consultorio,
              p.registro_medico,
              p.estado_laboral,
              COALESCE(
                      (
                          SELECT STRING_AGG(e.nombre, ', ' ORDER BY e.nombre)
                          FROM medico_especialidad me
                                   JOIN especialidad e ON e.id_especialidad = me.id_especialidad
                          WHERE me.id_medico = p.id_personal
                      ),
                      ''
              ) AS especialidad
          FROM vw_personal_detalle p
          WHERE p.tipo_personal = 'medico'
          ORDER BY p.nombre_completo \
          """
    filas = db.consulta(sql)
    return [
        {
            "id": f["id_personal"],
            "nombre": f["nombre_completo"],
            "especialidad": f["especialidad"],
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
    """Médicos activos de la especialidad con un bloque de horario ese día.

    Claves: {id, nombre, consultorio, bloques}; `bloques` trae un solo bloque con
    la primera hora de inicio y la última de fin del día consultado.
    """
    dia = _dia(fecha)
    sql = """
        SELECT
            p.id_personal,
            p.nombre_completo,
            p.consultorio,
            MIN(h.hora_inicio) AS desde,
            MAX(h.hora_fin) AS hasta
        FROM vw_personal_detalle p
        JOIN medico_especialidad me ON me.id_medico = p.id_personal
        JOIN especialidad e ON e.id_especialidad = me.id_especialidad
        JOIN horario_medico h ON h.id_medico = p.id_personal
        WHERE p.tipo_personal = 'medico'
          AND p.estado_laboral = 'activo'
          AND e.nombre = %s
          AND e.estado = 'activo'
          AND h.estado = 'activo'
          AND h.dia_semana = %s
        GROUP BY p.id_personal, p.nombre_completo, p.consultorio
        ORDER BY p.nombre_completo
    """
    filas = db.consulta(sql, (especialidad, dia))
    return [
        {
            "id": f["id_personal"],
            "nombre": f["nombre_completo"],
            "consultorio": f["consultorio"] or "",
            "bloques": [(_dia_visible(dia), _hora_texto(f["desde"]), _hora_texto(f["hasta"]))],
        }
        for f in filas
    ]


# ---------------------------------------------------------------- Pacientes
def _pacientes_detalle(where_sql: str = "", params: tuple = ()) -> list[dict]:
    """Pacientes con su cobertura (afiliado, convenio o particular).

    Claves: {id, tipo_doc, documento, nombre, nacimiento, genero, categoria,
    aseguradora, afiliacion, regimen, tipo_afiliacion, copago, convenio,
    codigo_empleado, telefonos, email, ciudad, codeudores}.
    """
    sql = f"""
        SELECT
            p.id_paciente,
            p.tipo_documento,
            p.numero_documento,
            p.nombre_completo,
            p.nacimiento,
            p.sexo,
            p.correo,
            p.id_codeudor,
            p.categoria,
            pa.via,
            pa.barrio,
            pa.municipio,
            a.numero_afiliacion,
            a.tipo_afiliacion,
            a.regimen,
            a.fecha_afiliacion,
            aseg.razon_social AS aseguradora,
            aseg.valor_copago,
            pc.codigo_empleado,
            pc.cargo_empresa,
            pc.fecha_vinculacion,
            ec.razon_social_empresa AS convenio,
            pt.requiere_anticipo,
            pt.observaciones_pago,
            COALESCE(tels.telefonos, ARRAY[]::text[]) AS telefonos,
            COALESCE(cods.codeudores, ARRAY[]::int[]) AS codeudores
        FROM vw_paciente_detalle p
        JOIN paciente pa ON pa.id_paciente = p.id_paciente
        LEFT JOIN afiliado a ON a.id_paciente = p.id_paciente
        LEFT JOIN particular pt ON pt.id_paciente = p.id_paciente
        LEFT JOIN aseguradora aseg ON aseg.id_aseguradora = a.id_aseguradora
        LEFT JOIN paciente_convenio pc ON pc.id_paciente = p.id_paciente
        LEFT JOIN convenio cv ON cv.id_convenio = pc.id_convenio
        LEFT JOIN empresa_convenio ec ON ec.nit_empresa = cv.nit_empresa
        LEFT JOIN LATERAL (
            SELECT ARRAY_AGG(pt.telefono ORDER BY pt.telefono) AS telefonos
            FROM paciente_telefono pt
            WHERE pt.id_paciente = p.id_paciente
        ) tels ON TRUE
        LEFT JOIN LATERAL (
            SELECT ARRAY_AGG(p2.id_paciente ORDER BY p2.id_paciente) AS codeudores
            FROM paciente p2
            WHERE p2.id_codeudor = p.id_paciente
        ) cods ON TRUE
        {where_sql}
        ORDER BY p.nombre_completo
    """
    filas = db.consulta(sql, params)
    categoria_map = {"afiliado": "Afiliado", "convenio": "Convenio", "particular": "Particular"}
    genero_map = {"F": "Femenino", "M": "Masculino", "O": "Otro"}
    salida = []
    for f in filas:
        salida.append({
            "id": f["id_paciente"],
            "tipo_doc": f["tipo_documento"],
            "documento": f["numero_documento"],
            "nombre": f["nombre_completo"],
            "nacimiento": f["nacimiento"],
            "genero": genero_map.get(f["sexo"], f["sexo"]),
            "categoria": categoria_map.get((f["categoria"] or "").lower(), f["categoria"] or "Particular"),
            "id_codeudor": f["id_codeudor"],
            "via": f["via"] or "",
            "barrio": f["barrio"] or "",
            "aseguradora": f["aseguradora"],
            "afiliacion": f["numero_afiliacion"],
            "regimen": f["regimen"],
            "tipo_afiliacion": f["tipo_afiliacion"],
            "fecha_afiliacion": f["fecha_afiliacion"],
            "copago": int(f["valor_copago"]) if f["valor_copago"] is not None else 0,
            "convenio": f["convenio"],
            "codigo_empleado": f["codigo_empleado"],
            "cargo_empresa": f["cargo_empresa"],
            "fecha_vinculacion": f["fecha_vinculacion"],
            "requiere_anticipo": f["requiere_anticipo"] or False,
            "observaciones_pago": f["observaciones_pago"] or "",
            "telefonos": list(f["telefonos"] or []),
            "email": f["correo"],
            "ciudad": f["municipio"],
            "codeudores": list(f["codeudores"] or []),
        })
    return salida


def pacientes(filtro: str = "") -> list[dict]:
    """Pacientes cuyo documento o nombre coincide con el filtro (vacío: todos).

    Claves: {id, nombre, documento, categoria, nacimiento}. La búsqueda por
    documento debe ignorar puntos y espacios (1.114.567.890 = 1114567890).
    """
    if not filtro.strip():
        filas = _pacientes_detalle()
    else:
        limpio = filtro.replace(".", "").replace(" ", "").strip()
        patron = f"%{limpio}%"
        patron_nom = f"%{filtro.strip()}%"
        where = """
            WHERE REPLACE(REPLACE(p.numero_documento, '.', ''), ' ', '') ILIKE %s
               OR p.nombre_completo ILIKE %s
        """
        filas = _pacientes_detalle(where, (patron, patron_nom))
    return [
        {
            "id": p["id"],
            "nombre": p["nombre"],
            "documento": p["documento"],
            "categoria": p["categoria"],
            "nacimiento": p["nacimiento"],
        }
        for p in filas
    ]


def paciente(pid: int) -> dict | None:
    filas = _pacientes_detalle("WHERE p.id_paciente = %s", (pid,))
    return filas[0] if filas else None


def paciente_por_doc(documento: str) -> dict | None:
    """Busca por documento exacto, ignorando puntos y espacios."""
    limpio = (documento or "").replace(".", "").replace(" ", "").strip()
    if not limpio:
        return None
    filas = _pacientes_detalle(
        "WHERE REPLACE(REPLACE(p.numero_documento, '.', ''), ' ', '') = %s",
        (limpio,),
    )
    return filas[0] if filas else None

# ---------------------------------------------------------------- Convenios y costos
def convenio(empresa: str) -> dict | None:
    return next((c for c in convenios() if c["empresa"] == empresa), None)


def convenio_vigente(c: dict) -> bool:
    """Vigencia del convenio (si la vista ya trae `vigente`, se usa esa)."""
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
    """Base, descuento y total según la categoría del paciente (sin SQL).

    Convenio vigente: descuenta su porcentaje. Convenio vencido: sin descuento.
    Afiliado: paga el copago de su aseguradora. Particular: valor total.
    Devuelve {base, descuento, total, detalle}.
    """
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
    filtro_tipo = "AND a.tipo_atencion = 'cita'" if solo_citas else ""
    sql = f"""
        SELECT
            a.id_atencion,
            a.fecha_atencion,
            a.hora_inicio,
            a.id_paciente,
            a.nombre_paciente,
            a.numero_documento,
            a.id_medico,
            a.nombre_medico,
            a.tipo_consulta,
            a.especialidad,
            a.estado_atencion,
            a.canal_agendamiento,
            a.motivo_consulta,
            t.hora_llegada
        FROM vw_agenda_del_dia a
        LEFT JOIN turno t ON t.id_atencion = a.id_atencion
        WHERE a.fecha_atencion BETWEEN %s AND %s
          {filtro_tipo}
        ORDER BY a.fecha_atencion, a.hora_inicio, a.id_atencion
    """
    filas = db.consulta(sql, (desde, hasta))
    canal_map = {
        "presencial": "Presencial",
        "telefonico": "Teléfono",
        "web": "Web",
    }
    return [
        {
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
            "estado": "por llegar" if f["estado_atencion"] == "programada" else f["estado_atencion"],
            "canal": canal_map.get(f["canal_agendamiento"], ""),
            "llegada": _hora_texto(f["hora_llegada"]),
            "motivo": f["motivo_consulta"] or "",
        }
        for f in filas
    ]


def citas_hoy() -> list[dict]:
    """Agenda de hoy, incluyendo los turnos sin cita."""
    return _citas_desde(HOY, HOY, solo_citas=False)


def atenciones_sin_factura(desde: date | None = None) -> list[dict]:
    """Atenciones en curso o finalizadas sin factura, desde la fecha indicada."""
    desde = desde or HOY - timedelta(days=30)
    ids_facturadas = {f["atencion_id"] for f in facturas()}
    return [
        atencion
        for atencion in _citas_desde(desde, HOY, solo_citas=False)
        if atencion["estado"] in ("en curso", "finalizada")
        and atencion["id"] not in ids_facturadas
    ]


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
    sql = """
          SELECT
              t.id_atencion,
              t.numero_turno,
              ad.id_paciente,
              t.prioridad,
              ad.estado_atencion,
              t.hora_llegada
          FROM turno t
                   JOIN vw_atencion_detalle ad ON ad.id_atencion = t.id_atencion
          WHERE ad.fecha_atencion = CURRENT_DATE
            AND ad.estado_atencion IN ('en espera', 'en curso')
          ORDER BY
              CASE WHEN t.prioridad = 'urgente' THEN 0 ELSE 1 END,
              t.numero_turno \
          """
    filas = db.consulta(sql)
    return [
        {
            "id": f["id_atencion"],
            "num": int(f["numero_turno"]),
            "paciente_id": f["id_paciente"],
            "prioridad": "Alta" if f["prioridad"] == "urgente" else "Normal",
            "estado": f["estado_atencion"],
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
            "atencion_id": f["id_atencion"],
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
            "numero_factura": f["numero_factura"],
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
        "       pd.correo, pd.id_supervisor, pd.consultorio, pd.registro_medico, pd.estado_laboral, "
        "       pd.tipo_personal, pd.cargo, pd.nivel_acceso, pd.fecha_ingreso, "
        "       sup.nombre_completo AS supervisor, "
        "       ARRAY(SELECT pt.telefono FROM personal_telefono pt "
        "             WHERE pt.id_personal = pd.id_personal ORDER BY pt.telefono) AS telefonos, "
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
            "tipo_doc": f["tipo_documento"],
            "numero_documento": f["numero_documento"],
            "documento": f"{f['tipo_documento']} {f['numero_documento']}",
            "nombre": f["nombre_completo"],
            "tipo": "Médico" if f["tipo_personal"] == "medico" else "Administrativo",
            "cargo": f["cargo"] or (f["especialidades"] or "Médico"),
            "ingreso": f["fecha_ingreso"],
            "correo": f["correo"] or "",
            "supervisor_id": f["id_supervisor"],
            "estado_laboral": f["estado_laboral"],
            "consultorio": f["consultorio"] or "",
            "registro_medico": f["registro_medico"] or "",
            "telefonos": list(f["telefonos"] or []),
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
            "dia": _dia_visible(f["dia_semana"]),
            "dia_db": f["dia_semana"],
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


# ---------------------------------------------------------------- Escritura (INSERT/UPDATE/DELETE)
# Todas las sentencias de escritura viven aqui. Las pantallas solo llaman a estas
# funciones; nunca escriben SQL directamente (regla del proyecto).


def _nombre_partes(nombre_completo: str) -> tuple[str, str | None, str, str | None]:
    """Divide un nombre completo en (primer, segundo, primer_apellido, segundo_apellido)."""
    partes = [p for p in str(nombre_completo or "").split() if p]
    if not partes:
        raise ValueError("El nombre no puede estar vacio.")
    if len(partes) == 1:
        return partes[0], None, "", None
    if len(partes) == 2:
        return partes[0], None, partes[1], None
    if len(partes) == 3:
        return partes[0], partes[1], partes[2], None
    return partes[0], partes[1], partes[2], " ".join(partes[3:])


def _id_estado(nombre_estado: str) -> int:
    fila = db.consulta_uno(
        "SELECT id_estado FROM estado_atencion WHERE nombre = %s", (nombre_estado,)
    )
    if not fila:
        raise ValueError(f"Estado de atencion no encontrado: {nombre_estado}")
    return fila["id_estado"]


def _id_tipo_consulta(nombre_tipo: str) -> int:
    fila = db.consulta_uno(
        "SELECT id_consulta FROM tipo_consulta WHERE nombre = %s", (nombre_tipo,)
    )
    if not fila:
        raise ValueError(f"Tipo de consulta no encontrado: {nombre_tipo}")
    return fila["id_consulta"]


def _id_especialidad(nombre_esp: str) -> int:
    fila = db.consulta_uno(
        "SELECT id_especialidad FROM especialidad WHERE nombre = %s", (nombre_esp,)
    )
    if not fila:
        raise ValueError(f"Especialidad no encontrada: {nombre_esp}")
    return fila["id_especialidad"]


def _id_medico_por_nombre(nombre_medico: str) -> int:
    fila = db.consulta_uno(
        "SELECT m.id_personal FROM medico m "
        "JOIN personal p ON p.id_personal = m.id_personal "
        "WHERE CONCAT_WS(' ', p.primer_nombre, p.primer_apellido) = %s",
        (nombre_medico,),
    )
    if not fila:
        raise ValueError(f"Medico no encontrado: {nombre_medico}")
    return fila["id_personal"]


def _id_personal_por_nombre(nombre_completo: str) -> int:
    fila = db.consulta_uno(
        "SELECT id_personal FROM vw_personal_detalle WHERE nombre_completo = %s LIMIT 1",
        ((nombre_completo or "").strip(),),
    )
    if not fila:
        raise ValueError(f"Personal no encontrado: {nombre_completo}")
    return fila["id_personal"]


def _id_convenio_por_empresa(empresa: str) -> int:
    fila = db.consulta_uno(
        "SELECT c.id_convenio FROM convenio c "
        "JOIN empresa_convenio e ON e.nit_empresa = c.nit_empresa "
        "WHERE e.razon_social_empresa = %s", (empresa,)
    )
    if not fila:
        raise ValueError(f"Convenio no encontrado para empresa: {empresa}")
    return fila["id_convenio"]


def _id_aseguradora_por_razon(razon_social: str) -> int:
    fila = db.consulta_uno(
        "SELECT id_aseguradora FROM aseguradora WHERE razon_social = %s", (razon_social,)
    )
    if not fila:
        raise ValueError(f"Aseguradora no encontrada: {razon_social}")
    return fila["id_aseguradora"]


def _id_categoria_servicio(nombre_cat: str) -> int:
    fila = db.consulta_uno(
        "SELECT id_categoria_servicio FROM categoria_servicio WHERE nombre = %s",
        (nombre_cat,),
    )
    if not fila:
        raise ValueError(f"Categoria de servicio no encontrada: {nombre_cat}")
    return fila["id_categoria_servicio"]


def _id_servicio_por_nombre(nombre_servicio: str) -> int:
    fila = db.consulta_uno(
        "SELECT id_servicio FROM servicio_adicional WHERE nombre = %s",
        (nombre_servicio,),
    )
    if not fila:
        raise ValueError(f"Servicio no encontrado: {nombre_servicio}")
    return fila["id_servicio"]


def _id_medio_pago_por_nombre(nombre_medio: str) -> int:
    fila = db.consulta_uno(
        "SELECT id_medio_pago FROM medio_pago WHERE nombre = %s", (nombre_medio,)
    )
    if not fila:
        raise ValueError(f"Medio de pago no encontrado: {nombre_medio}")
    return fila["id_medio_pago"]


def _canal_db(canal: str) -> str:
    """Mapea el canal de la UI al valor admitido por la DB (presencial/telefonico/web)."""
    return {
        "Presencial": "presencial",
        "Teléfono": "telefonico",
        "Telefono": "telefonico",
        "WhatsApp": "web",
        "Web": "web",
    }.get((canal or "").strip(), "presencial")


def _numero_turno_siguiente() -> int:
    """Devuelve el siguiente numero de turno para hoy (1, 2, ...)."""
    fila = db.consulta_uno(
        "SELECT COALESCE(MAX(t.numero_turno), 0) + 1 AS n "
        "FROM turno t JOIN atencion_medica am ON am.id_atencion = t.id_atencion "
        "WHERE am.fecha_atencion = CURRENT_DATE"
    )
    return int(fila["n"])


# ---------------------------------------------------------------- Pacientes (escritura)
def registrar_paciente(
        tipo_doc: str,
        numero_documento: str,
        nombre: str,
        nacimiento,
        genero: str,
        ciudad: str,
        categoria: str,
        email: str | None = None,
        telefonos: list[str] | None = None,
        # Datos de afiliado
        numero_afiliacion: str | None = None,
        tipo_afiliacion: str | None = None,
        regimen: str | None = None,
        id_aseguradora: int | None = None,
        copago: float | None = None,
        # Datos de convenio
        codigo_empleado: str | None = None,
        id_convenio: int | None = None,
) -> int:
    """Registra un paciente nuevo y devuelve su id_paciente.

    Inserta en `paciente`, en su tabla de subtipo (afiliado / particular /
    paciente_convenio) y sus teléfonos en una sola transacción atómica.
    """
    p1, p2, p_a1, p_a2 = _nombre_partes(nombre)
    if not p_a1:
        raise ValueError("Ingrese al menos primer nombre y primer apellido.")

    doc_limpio = (numero_documento or "").replace(".", "").replace(" ", "").strip()
    if not doc_limpio:
        raise ValueError("El número de documento es obligatorio.")

    # Deduplicar teléfonos y validar longitud mínima (CHECK char_length >= 7)
    tels_unicos = list(dict.fromkeys(t.strip() for t in (telefonos or []) if t.strip()))
    for tel in tels_unicos:
        if len(tel) < 7:
            raise ValueError(f"El teléfono «{tel}» debe tener al menos 7 caracteres.")

    sexo = {"Femenino": "F", "Masculino": "M", "Otro": "O"}.get(genero, "O")

    try:
        with db.conexion() as con:
            with con.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO paciente
                    (tipo_documento, numero_documento, primer_nombre, segundo_nombre,
                     primer_apellido, segundo_apellido, nacimiento, sexo, correo,
                     municipio, fecha_registro)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, CURRENT_DATE)
                        RETURNING id_paciente
                    """,
                    (tipo_doc, doc_limpio, p1, p2, p_a1, p_a2, nacimiento, sexo,
                     email or None, ciudad),
                )
                id_paciente = cur.fetchone()["id_paciente"]

                if categoria == "Afiliado":
                    if not (numero_afiliacion and tipo_afiliacion and regimen and id_aseguradora):
                        raise ValueError("Faltan datos de afiliación (aseguradora, número, régimen y tipo).")
                    cur.execute(
                        """
                        INSERT INTO afiliado
                        (id_paciente, numero_afiliacion, tipo_afiliacion, regimen,
                         fecha_afiliacion, id_aseguradora)
                        VALUES (%s, %s, %s, %s, CURRENT_DATE, %s)
                        """,
                        (id_paciente, numero_afiliacion.strip(), tipo_afiliacion.lower(),
                         regimen.lower(), id_aseguradora),
                    )
                elif categoria == "Convenio":
                    if not (codigo_empleado and id_convenio):
                        raise ValueError("Faltan datos del convenio (convenio y código de empleado).")
                    cur.execute(
                        """
                        INSERT INTO paciente_convenio
                            (id_paciente, codigo_empleado, fecha_vinculacion, id_convenio)
                        VALUES (%s, %s, CURRENT_DATE, %s)
                        """,
                        (id_paciente, codigo_empleado.strip(), id_convenio),
                    )
                else:  # Particular
                    cur.execute(
                        "INSERT INTO particular (id_paciente) VALUES (%s)",
                        (id_paciente,),
                    )

                for tel in tels_unicos:
                    cur.execute(
                        "INSERT INTO paciente_telefono (id_paciente, telefono) VALUES (%s, %s)",
                        (id_paciente, tel),
                    )
    except Exception as exc:
        msg = str(exc)
        if "uq_paciente_doc" in msg:
            raise ValueError("Ya existe un paciente registrado con ese tipo y número de documento.") from exc
        if "uq_afiliado_num" in msg:
            raise ValueError("Ese número de afiliación ya está registrado para esa aseguradora.") from exc
        if "uq_paciente_convenio_cod" in msg:
            raise ValueError("Ese código de empleado ya está registrado en ese convenio.") from exc
        if "ck_paciente_nacimiento" in msg:
            raise ValueError("La fecha de nacimiento no puede ser posterior a hoy.") from exc
        raise

    return id_paciente


def actualizar_paciente(id_paciente: int, generales: dict, categoria: dict,
                        telefonos: list[str]) -> None:
    """Actualiza los datos del paciente, su subtipo y sus teléfonos."""
    p1, p2, a1, a2 = _nombre_partes(generales["nombre"])
    if not p1 or not a1:
        raise ValueError("Ingrese al menos un nombre y un apellido.")
    tels = list(dict.fromkeys(t.strip() for t in telefonos if t.strip()))
    if any(len(t) < 7 for t in tels):
        raise ValueError("Cada teléfono debe tener al menos 7 caracteres.")
    sexo = {"Femenino": "F", "Masculino": "M", "Otro": "O"}.get(generales["genero"], generales["genero"])
    paciente_actual = paciente(id_paciente)
    if not paciente_actual:
        raise ValueError("No se encontró el paciente.")

    with db.conexion() as con:
        with con.cursor() as cur:
            cur.execute(
                "UPDATE paciente SET tipo_documento = %s, numero_documento = %s, "
                "primer_nombre = %s, segundo_nombre = %s, primer_apellido = %s, "
                "segundo_apellido = %s, nacimiento = %s, sexo = %s, correo = %s, "
                "via = %s, barrio = %s, municipio = %s, id_codeudor = %s "
                "WHERE id_paciente = %s",
                (generales["tipo_documento"], generales["numero_documento"].strip(),
                 p1, p2, a1, a2, generales["nacimiento"], sexo,
                 generales.get("correo") or None, generales.get("via") or None,
                 generales.get("barrio") or None, generales.get("municipio") or None,
                 generales.get("id_codeudor"), id_paciente),
            )
            if cur.rowcount != 1:
                raise ValueError("No se pudo actualizar el paciente.")
            if paciente_actual["categoria"] == "Afiliado":
                cur.execute(
                    "UPDATE afiliado SET numero_afiliacion = %s, tipo_afiliacion = %s, "
                    "regimen = %s, fecha_afiliacion = %s, id_aseguradora = %s "
                    "WHERE id_paciente = %s",
                    (categoria["numero_afiliacion"], categoria["tipo_afiliacion"],
                     categoria["regimen"], categoria["fecha_afiliacion"],
                     categoria["id_aseguradora"], id_paciente),
                )
            elif paciente_actual["categoria"] == "Particular":
                cur.execute(
                    "UPDATE particular SET requiere_anticipo = %s, observaciones_pago = %s "
                    "WHERE id_paciente = %s",
                    (categoria["requiere_anticipo"], categoria.get("observaciones_pago"), id_paciente),
                )
            else:
                cur.execute(
                    "UPDATE paciente_convenio SET codigo_empleado = %s, cargo_empresa = %s, "
                    "fecha_vinculacion = %s, id_convenio = %s WHERE id_paciente = %s",
                    (categoria["codigo_empleado"], categoria.get("cargo_empresa"),
                     categoria["fecha_vinculacion"], categoria["id_convenio"], id_paciente),
                )
            cur.execute("DELETE FROM paciente_telefono WHERE id_paciente = %s", (id_paciente,))
            for telefono in tels:
                cur.execute(
                    "INSERT INTO paciente_telefono (id_paciente, telefono) VALUES (%s, %s)",
                    (id_paciente, telefono),
                )


def eliminar_paciente(id_paciente: int) -> None:
    """Elimina un paciente solo si no tiene atenciones ni es codeudor de otro."""
    with db.conexion() as con:
        with con.cursor() as cur:
            for tabla in ("afiliado", "particular", "paciente_convenio"):
                cur.execute(f"DELETE FROM {tabla} WHERE id_paciente = %s", (id_paciente,))
            cur.execute(
                "DELETE FROM paciente p WHERE p.id_paciente = %s "
                "AND NOT EXISTS (SELECT 1 FROM atencion_medica am WHERE am.id_paciente = p.id_paciente) "
                "AND NOT EXISTS (SELECT 1 FROM paciente p2 WHERE p2.id_codeudor = p.id_paciente)",
                (id_paciente,),
            )
            if cur.rowcount != 1:
                raise ValueError("No se puede eliminar: el paciente tiene atenciones o codeudores asociados.")


# ---------------------------------------------------------------- Citas (escritura)
def _validar_disponibilidad_cita(
        cur,
        medico_id: int,
        paciente_id: int,
        fecha: date,
        h_inicio: time,
        h_fin: time,
        excluir_atencion_id: int | None = None,
) -> None:
    """Valida horario del médico y ausencia de cruces (médico y paciente)."""
    dia = _dia(fecha)

    # 1. Verificar que el médico esté activo
    cur.execute(
        "SELECT estado_laboral FROM personal WHERE id_personal = %s",
        (medico_id,),
    )
    med = cur.fetchone()
    if not med or med["estado_laboral"] != "activo":
        raise ValueError("El médico seleccionado no está activo.")

    # 2. Verificar que la hora caiga dentro de un bloque activo del médico ese día (H6 c3)
    cur.execute(
        """
        SELECT 1
        FROM horario_medico
        WHERE id_medico = %s
          AND dia_semana = %s
          AND estado = 'activo'
          AND hora_inicio <= %s
          AND hora_fin >= %s
            LIMIT 1
        """,
        (medico_id, dia, h_inicio, h_fin),
    )
    if not cur.fetchone():
        raise ValueError(
            f"La hora {_hora_texto(h_inicio)}–{_hora_texto(h_fin)} está fuera del horario "
            f"del médico para el día {dia}."
        )

    # 3. Verificar que el médico no tenga otra atención activa en ese horario (H6 c2)
    filtro_excl = "AND am.id_atencion <> %s" if excluir_atencion_id is not None else ""
    params_med: list = [medico_id, fecha]
    if excluir_atencion_id is not None:
        params_med.append(excluir_atencion_id)
    params_med.extend([h_fin, h_inicio])

    cur.execute(
        f"""
        SELECT am.hora_inicio
        FROM atencion_medica am
        JOIN estado_atencion ea ON ea.id_estado = am.id_estado
        WHERE am.id_medico = %s
          AND am.fecha_atencion = %s
          AND ea.nombre <> 'cancelada'
          {filtro_excl}
          AND am.hora_inicio < %s
          AND COALESCE(am.hora_fin, am.hora_inicio + INTERVAL '30 minutes') > %s
        LIMIT 1
        """,
        tuple(params_med),
    )
    cruce_med = cur.fetchone()
    if cruce_med:
        raise ValueError(
            f"El médico ya tiene una atención a las {_hora_texto(cruce_med['hora_inicio'])} en esa fecha."
        )

    # 4. Verificar que el paciente no tenga otra atención activa a la misma hora (H6 c4)
    params_pac: list = [paciente_id, fecha]
    if excluir_atencion_id is not None:
        params_pac.append(excluir_atencion_id)
    params_pac.extend([h_fin, h_inicio])

    cur.execute(
        f"""
        SELECT am.hora_inicio
        FROM atencion_medica am
        JOIN estado_atencion ea ON ea.id_estado = am.id_estado
        WHERE am.id_paciente = %s
          AND am.fecha_atencion = %s
          AND ea.nombre <> 'cancelada'
          {filtro_excl}
          AND am.hora_inicio < %s
          AND COALESCE(am.hora_fin, am.hora_inicio + INTERVAL '30 minutes') > %s
        LIMIT 1
        """,
        tuple(params_pac),
    )
    cruce_pac = cur.fetchone()
    if cruce_pac:
        raise ValueError(
            f"El paciente ya tiene otra cita o atención a las {_hora_texto(cruce_pac['hora_inicio'])} en esa fecha."
        )


def agendar_cita(
        paciente_id: int,
        medico_id: int,
        tipo_consulta_nombre: str,
        especialidad_nombre: str | None,
        fecha,
        hora: str,
        canal: str,
        motivo: str | None = None,
) -> int:
    """Crea una cita programada validando horario y cruces en una transacción."""
    id_consulta = _id_tipo_consulta(tipo_consulta_nombre)
    id_especialidad = _id_especialidad(especialidad_nombre) if especialidad_nombre else None
    id_estado = _id_estado("programada")

    dur = DURACION_TIPO.get(tipo_consulta_nombre, 30)
    h_inicio = datetime.strptime(hora, "%H:%M").time()
    h_fin = (datetime.combine(date.today(), h_inicio) + timedelta(minutes=dur)).time()

    with db.conexion() as con:
        with con.cursor() as cur:
            _validar_disponibilidad_cita(cur, medico_id, paciente_id, fecha, h_inicio, h_fin)
            cur.execute(
                """
                INSERT INTO atencion_medica
                (fecha_atencion, hora_inicio, hora_fin, motivo_consulta,
                 id_paciente, id_medico, id_consulta, id_especialidad, id_estado)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id_atencion
                """,
                (fecha, h_inicio, h_fin, motivo, paciente_id, medico_id,
                 id_consulta, id_especialidad, id_estado),
            )
            id_atencion = cur.fetchone()["id_atencion"]
            cur.execute(
                "INSERT INTO cita (id_atencion, canal_agendamiento) VALUES (%s, %s)",
                (id_atencion, _canal_db(canal)),
            )
    return id_atencion


def cancelar_cita(atencion_id: int, motivo: str) -> int:
    """Marca una cita programada como cancelada con motivo obligatorio."""
    motivo = (motivo or "").strip()
    if not motivo:
        raise ValueError("El motivo de cancelación es obligatorio.")

    with db.conexion() as con:
        with con.cursor() as cur:
            cur.execute(
                """
                SELECT ea.nombre AS estado
                FROM atencion_medica am
                         JOIN estado_atencion ea ON ea.id_estado = am.id_estado
                WHERE am.id_atencion = %s
                """,
                (atencion_id,),
            )
            fila = cur.fetchone()
            if not fila:
                raise ValueError("Cita no encontrada.")
            if fila["estado"] != "programada":
                raise ValueError(
                    f"Solo se pueden cancelar citas programadas (estado actual: {fila['estado']})."
                )

            cur.execute(
                """
                UPDATE atencion_medica
                SET id_estado = (SELECT id_estado FROM estado_atencion WHERE nombre = 'cancelada'),
                    motivo_cancelacion = %s
                WHERE id_atencion = %s
                """,
                (motivo, atencion_id),
            )
            return cur.rowcount


def reprogramar_cita(atencion_id: int, fecha, hora: str) -> int:
    """Reprograma una cita programada conservando su id_atencion y validando cruces."""
    with db.conexion() as con:
        with con.cursor() as cur:
            cur.execute(
                """
                SELECT
                    am.id_medico,
                    am.id_paciente,
                    ea.nombre AS estado,
                    tc.nombre AS tipo_consulta
                FROM atencion_medica am
                         JOIN estado_atencion ea ON ea.id_estado = am.id_estado
                         JOIN tipo_consulta tc ON tc.id_consulta = am.id_consulta
                WHERE am.id_atencion = %s
                """,
                (atencion_id,),
            )
            fila = cur.fetchone()
            if not fila:
                raise ValueError("Cita no encontrada.")
            if fila["estado"] != "programada":
                raise ValueError(
                    f"Solo se pueden reprogramar citas programadas (estado actual: {fila['estado']})."
                )

            dur = DURACION_TIPO.get(fila["tipo_consulta"], 30)
            h_inicio = datetime.strptime(hora, "%H:%M").time()
            h_fin = (datetime.combine(date.today(), h_inicio) + timedelta(minutes=dur)).time()

            _validar_disponibilidad_cita(
                cur,
                fila["id_medico"],
                fila["id_paciente"],
                fecha,
                h_inicio,
                h_fin,
                excluir_atencion_id=atencion_id,
            )

            cur.execute(
                """
                UPDATE atencion_medica
                SET fecha_atencion = %s, hora_inicio = %s, hora_fin = %s
                WHERE id_atencion = %s
                """,
                (fecha, h_inicio, h_fin, atencion_id),
            )
            return cur.rowcount

# ---------------------------------------------------------------- Sala de espera (escritura)
def registrar_llegada(atencion_id: int) -> int:
    """Valida que la cita sea programada de hoy y la pasa a 'en curso'."""
    with db.conexion() as con:
        with con.cursor() as cur:
            cur.execute(
                """
                SELECT
                    am.fecha_atencion,
                    ea.nombre AS estado,
                    (am.fecha_atencion = CURRENT_DATE) AS es_hoy
                FROM atencion_medica am
                         JOIN estado_atencion ea ON ea.id_estado = am.id_estado
                WHERE am.id_atencion = %s
                """,
                (atencion_id,),
            )
            fila = cur.fetchone()
            if not fila:
                raise ValueError("Cita no encontrada.")
            if fila["estado"] in ("en curso", "finalizada"):
                raise ValueError("La llegada de esta cita ya fue registrada.")
            if fila["estado"] == "cancelada":
                raise ValueError("No se puede registrar la llegada de una cita cancelada.")
            if fila["estado"] != "programada":
                raise ValueError(f"La atención no está programada (estado actual: {fila['estado']}).")
            if not fila["es_hoy"]:
                raise ValueError(
                    f"Solo se puede registrar la llegada de citas de hoy "
                    f"(fecha de la cita: {fila['fecha_atencion']})."
                )

            cur.execute(
                """
                UPDATE atencion_medica
                SET id_estado = (SELECT id_estado FROM estado_atencion WHERE nombre = 'en curso')
                WHERE id_atencion = %s
                """,
                (atencion_id,),
            )
            return cur.rowcount


def asignar_turno(
        paciente_id: int,
        medico_id: int,
        tipo_consulta_nombre: str,
        especialidad_nombre: str | None,
        prioridad: str,
        motivo: str | None = None,
) -> int:
    """Crea un turno sin cita (atencion_medica + turno) en una sola transacción."""
    id_consulta = _id_tipo_consulta(tipo_consulta_nombre)
    id_especialidad = _id_especialidad(especialidad_nombre) if especialidad_nombre else None
    id_estado = _id_estado("en espera")
    ahora = datetime.now().time().replace(microsecond=0)
    dia_hoy = _dia(date.today())
    prio_db = "urgente" if (prioridad or "").startswith("Alta") else "normal"

    with db.conexion() as con:
        with con.cursor() as cur:
            # 1. Validar que el médico esté activo y tenga bloque de horario en este momento
            cur.execute(
                """
                SELECT 1
                FROM personal p
                         JOIN horario_medico hm ON hm.id_medico = p.id_personal
                WHERE p.id_personal = %s
                  AND p.estado_laboral = 'activo'
                  AND hm.estado = 'activo'
                  AND hm.dia_semana = %s
                  AND hm.hora_inicio <= %s
                  AND hm.hora_fin > %s
                    LIMIT 1
                """,
                (medico_id, dia_hoy, ahora, ahora),
            )
            if not cur.fetchone():
                raise ValueError("El médico seleccionado no está disponible en este horario.")

            # 2. Validar que el médico no tenga ya una atención 'en curso'
            cur.execute(
                """
                SELECT 1
                FROM atencion_medica am
                         JOIN estado_atencion ea ON ea.id_estado = am.id_estado
                WHERE am.id_medico = %s
                  AND am.fecha_atencion = CURRENT_DATE
                  AND ea.nombre = 'en curso'
                    LIMIT 1
                """,
                (medico_id,),
            )
            if cur.fetchone():
                raise ValueError("El médico ya tiene una atención en curso en este momento.")

            # 3. Insertar en atencion_medica y obtener el ID generado
            cur.execute(
                """
                INSERT INTO atencion_medica
                (fecha_atencion, hora_inicio, motivo_consulta,
                 id_paciente, id_medico, id_consulta, id_especialidad, id_estado)
                VALUES (CURRENT_DATE, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id_atencion
                """,
                (ahora, motivo, paciente_id, medico_id, id_consulta, id_especialidad, id_estado),
            )
            id_atencion = cur.fetchone()["id_atencion"]

            # 4. Calcular el consecutivo diario e insertar en turno usando la misma transacción
            cur.execute(
                """
                SELECT COALESCE(MAX(t.numero_turno), 0) + 1 AS sig
                FROM turno t
                         JOIN atencion_medica am ON am.id_atencion = t.id_atencion
                WHERE am.fecha_atencion = CURRENT_DATE
                """
            )
            numero = int(cur.fetchone()["sig"])

            cur.execute(
                """
                INSERT INTO turno (id_atencion, numero_turno, prioridad, hora_llegada)
                VALUES (%s, %s, %s, %s)
                """,
                (id_atencion, numero, prio_db, ahora),
            )
    return id_atencion


# ---------------------------------------------------------------- Facturacion (escritura)
def generar_factura(atencion_id: int, fecha_atencion: date | None = None) -> int:
    """Cierra una atención y genera su factura en una transacción."""
    fecha_atencion = fecha_atencion or HOY
    atencion = next(
        (a for a in _citas_desde(fecha_atencion, fecha_atencion, solo_citas=False)
         if a["id"] == atencion_id),
        None,
    )
    if not atencion or atencion["estado"] not in ("en curso", "finalizada"):
        raise ValueError("La atención debe estar en curso o finalizada para facturarla.")
    if any(f["atencion_id"] == atencion_id for f in facturas()):
        raise ValueError("Esta atención ya tiene una factura.")

    paciente_actual = paciente(atencion["paciente_id"])
    if not paciente_actual:
        raise ValueError("No se encontró el paciente de la atención.")
    costo = calcular_costo(paciente_actual, atencion["tipo"])
    cargos_atencion = [
        cargo for cargo in cargos(fecha_atencion)
        if cargo["cita_id"] == atencion_id
    ]
    total_servicios = sum(cargo["cantidad"] * cargo["unitario"] for cargo in cargos_atencion)

    with db.conexion() as con:
        with con.cursor() as cur:
            cur.execute(
                "INSERT INTO factura (id_atencion, valor_consulta, valor_descuento, "
                "total_servicios, estado_pago) VALUES (%s, %s, %s, %s, %s) "
                "RETURNING numero_factura",
                (atencion_id, costo["base"], costo["descuento"], total_servicios, "pendiente"),
            )
            numero_factura = cur.fetchone()["numero_factura"]
            if atencion["estado"] == "en curso":
                cur.execute(
                    "UPDATE atencion_medica SET "
                    "id_estado = (SELECT id_estado FROM estado_atencion WHERE nombre = 'finalizada'), "
                    "hora_fin = CURRENT_TIME WHERE id_atencion = %s",
                    (atencion_id,),
                )
                if cur.rowcount != 1:
                    raise ValueError("No se pudo finalizar la atención.")
    return int(numero_factura)


def cargar_servicio(atencion_id: int, servicio_nombre: str, cantidad: int,
                    valor_unitario: float | None = None,
                    fecha_atencion: date | None = None) -> int:
    """Registra un cargo de servicio adicional a una atencion. Devuelve numero_cargo."""
    fecha_atencion = fecha_atencion or HOY
    atencion = next(
        (a for a in _citas_desde(fecha_atencion, fecha_atencion, solo_citas=False)
         if a["id"] == atencion_id),
        None,
    )
    if not atencion or atencion["estado"] != "en curso":
        raise ValueError("Solo se pueden cargar servicios a una atención en curso.")
    if any(f["atencion_id"] == atencion_id for f in facturas()):
        raise ValueError("No se pueden agregar servicios después de generar la factura.")
    id_servicio = _id_servicio_por_nombre(servicio_nombre)
    if valor_unitario is None:
        fila = db.consulta_uno(
            "SELECT tarifa_actual FROM servicio_adicional WHERE id_servicio = %s",
            (id_servicio,),
        )
        valor_unitario = float(fila["tarifa_actual"])
    return db.ejecutar(
        """
        INSERT INTO cargo_servicio
            (fecha_cargo, hora_cargo, cantidad, valor_unitario, id_atencion, id_servicio)
        VALUES (CURRENT_DATE, CURRENT_TIME, %s, %s, %s, %s)
        """,
        (cantidad, valor_unitario, atencion_id, id_servicio),
    )


def registrar_pago(numero_factura: int, medio_pago_nombre: str, valor_pagado: float,
                   referencia: str | None = None) -> int:
    """Registra un pago y actualiza el estado de la factura. Devuelve numero_pago."""
    if valor_pagado <= 0:
        raise ValueError("El valor del pago debe ser mayor que cero.")
    deuda_actual = next(
        (d for d in deudas() if d["numero_factura"] == numero_factura),
        None,
    )
    id_medio = _id_medio_pago_por_nombre(medio_pago_nombre)
    with db.conexion() as con:
        with con.cursor() as cur:
            cur.execute(
                "SELECT COALESCE(SUM(valor_pagado), 0) AS total_pagado "
                "FROM pago WHERE numero_factura = %s",
                (numero_factura,),
            )
            total_pagado = float(cur.fetchone()["total_pagado"])
            cur.execute(
                "SELECT valor_consulta - valor_descuento + total_servicios AS total "
                "FROM factura WHERE numero_factura = %s",
                (numero_factura,),
            )
            factura = cur.fetchone()
            if not factura:
                raise ValueError("No se encontró la factura seleccionada.")
            total = float(factura["total"])
            saldo = total - total_pagado
            if valor_pagado > saldo:
                raise ValueError(f"El pago no puede superar el saldo de {dinero(saldo)}.")
            cur.execute(
                """
                INSERT INTO pago
                    (fecha_pago, hora_pago, valor_pagado, referencia,
                     numero_factura, id_medio_pago)
                VALUES (CURRENT_DATE, CURRENT_TIME, %s, %s, %s, %s)
                RETURNING numero_pago
                """,
                (valor_pagado, referencia, numero_factura, id_medio),
            )
            numero_pago = cur.fetchone()["numero_pago"]
            total_pagado += valor_pagado
            if total_pagado >= total:
                estado = "pagada"
            elif total_pagado > 0:
                estado = "parcial"
            else:
                estado = "pendiente"
            cur.execute(
                "UPDATE factura SET estado_pago = %s WHERE numero_factura = %s",
                (estado, numero_factura),
            )
            if deuda_actual:
                pagado_antes_de_deuda = max(total - deuda_actual["inicial"], 0)
                abonado_desde_deuda = max(total_pagado - pagado_antes_de_deuda, 0)
                cur.execute(
                    "UPDATE deuda SET "
                    "saldo_pendiente = GREATEST(0, monto_inicial - %s), "
                    "estado = CASE "
                    "WHEN monto_inicial - %s <= 0 THEN 'saldada' "
                    "WHEN fecha_vencimiento < CURRENT_DATE THEN 'vencida' "
                    "ELSE 'vigente' END "
                    "WHERE numero_factura = %s",
                    (abonado_desde_deuda, abonado_desde_deuda, numero_factura),
                )
    return numero_pago


# ---------------------------------------------------------------- Deudas (escritura)
def registrar_deuda(numero_factura: int, saldo_pendiente: float, fecha_vencimiento) -> int:
    """Registra una deuda por el saldo restante de una factura."""
    if saldo_pendiente <= 0:
        raise ValueError("El saldo pendiente debe ser mayor que cero.")
    with db.conexion() as con:
        with con.cursor() as cur:
            cur.execute(
                "INSERT INTO deuda (numero_factura, monto_inicial, saldo_pendiente, fecha_vencimiento) "
                "VALUES (%s, %s, %s, %s) RETURNING id_deuda",
                (numero_factura, saldo_pendiente, saldo_pendiente, fecha_vencimiento),
            )
            return int(cur.fetchone()["id_deuda"])


def registrar_abono(numero_factura: int, valor: float,
                    medio_pago_nombre: str = "Efectivo",
                    referencia: str | None = None) -> int:
    """Registra un abono a una factura/deuda. Devuelve numero_pago."""
    return registrar_pago(numero_factura, medio_pago_nombre, valor, referencia)


def asociar_codeudor(paciente_id: int, codeudor_id: int) -> int:
    """Asigna un codeudor a un paciente. Devuelve filas afectadas."""
    return db.ejecutar(
        "UPDATE paciente SET id_codeudor = %s WHERE id_paciente = %s",
        (codeudor_id, paciente_id),
    )


# ---------------------------------------------------------------- Tarifas (escritura)
def actualizar_tarifa(tipo_consulta_nombre: str, nuevo_costo: float) -> int:
    """Actualiza el costo vigente de un tipo de consulta. Devuelve filas afectadas."""
    if nuevo_costo <= 0:
        raise ValueError("El costo debe ser mayor que cero.")
    return db.ejecutar(
        "UPDATE tipo_consulta SET costo_actual = %s WHERE nombre = %s",
        (nuevo_costo, tipo_consulta_nombre),
    )


# ---------------------------------------------------------------- Convenios (escritura)
def crear_convenio(
    nit_empresa: str,
    razon_social_empresa: str,
    porcentaje_descuento: float,
    beneficios: str,
    fecha_inicio,
    fecha_fin,
    id_administrativo: int,
) -> int:
    """Crea una empresa y su convenio. Devuelve id_convenio."""
    with db.conexion() as con:
        with con.cursor() as cur:
            cur.execute(
                "INSERT INTO empresa_convenio (nit_empresa, razon_social_empresa) VALUES (%s, %s)",
                (nit_empresa, razon_social_empresa),
            )
            cur.execute(
                """
                INSERT INTO convenio
                    (nit_empresa, porcentaje_descuento, beneficios,
                     fecha_inicio, fecha_fin, id_administrativo)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id_convenio
                """,
                (nit_empresa, porcentaje_descuento, beneficios,
                 fecha_inicio, fecha_fin, id_administrativo),
            )
            return cur.fetchone()["id_convenio"]


def actualizar_convenio(id_convenio: int, nit_empresa: str, razon_social_empresa: str,
                        porcentaje_descuento: float, beneficios: str,
                        fecha_inicio, fecha_fin, id_administrativo: int) -> int:
    """Actualiza los datos de empresa y las condiciones del convenio."""
    if fecha_fin < fecha_inicio:
        raise ValueError("La fecha de fin no puede ser anterior a la de inicio.")
    with db.conexion() as con:
        with con.cursor() as cur:
            cur.execute(
                "UPDATE empresa_convenio SET razon_social_empresa = %s WHERE nit_empresa = %s",
                (razon_social_empresa, nit_empresa),
            )
            cur.execute(
                "UPDATE convenio SET porcentaje_descuento = %s, beneficios = %s, "
                "fecha_inicio = %s, fecha_fin = %s, id_administrativo = %s "
                "WHERE id_convenio = %s",
                (porcentaje_descuento, beneficios, fecha_inicio, fecha_fin,
                 id_administrativo, id_convenio),
            )
            return cur.rowcount


def desactivar_convenio(id_convenio: int) -> int:
    return db.ejecutar("UPDATE convenio SET estado = 'inactivo' WHERE id_convenio = %s", (id_convenio,))


# ---------------------------------------------------------------- Catalogos (escritura)
def crear_especialidad(nombre: str, descripcion: str) -> int:
    """Crea una especialidad. Devuelve id_especialidad."""
    return _insert_returning(
        "INSERT INTO especialidad (nombre, descripcion) VALUES (%s, %s) RETURNING id_especialidad",
        (nombre, descripcion),
    )


def actualizar_especialidad(id_especialidad: int, nombre: str, descripcion: str, estado: str) -> int:
    if estado not in ("activo", "inactivo"):
        raise ValueError("Estado de especialidad inválido.")
    return db.ejecutar(
        "UPDATE especialidad SET nombre = %s, descripcion = %s, estado = %s WHERE id_especialidad = %s",
        (nombre.strip(), descripcion.strip() or None, estado, id_especialidad),
    )


def desactivar_especialidad(id_especialidad: int) -> int:
    return db.ejecutar("UPDATE especialidad SET estado = 'inactivo' WHERE id_especialidad = %s", (id_especialidad,))


def _insert_returning(sql: str, params: tuple) -> int:
    fila = db.consulta_uno(sql, params)
    if not fila:
        return 0
    clave = next(iter(fila))
    return int(fila[clave])


def crear_aseguradora(
    nit: str, razon_social: str, cobertura: float, copago: float,
    telefono: str | None = None,
) -> int:
    """Crea una aseguradora y su telefono de contacto. Devuelve id_aseguradora."""
    with db.conexion() as con:
        with con.cursor() as cur:
            cur.execute(
                """
                INSERT INTO aseguradora
                    (nit, razon_social, porcentaje_cobertura, valor_copago)
                VALUES (%s, %s, %s, %s) RETURNING id_aseguradora
                """,
                (nit, razon_social, cobertura, copago),
            )
            id_aseg = cur.fetchone()["id_aseguradora"]
            if telefono:
                cur.execute(
                    "INSERT INTO aseguradora_telefono (id_aseguradora, telefono_contacto) VALUES (%s, %s)",
                    (id_aseg, telefono),
                )
            return id_aseg


def actualizar_aseguradora(id_aseguradora: int, nit: str, razon_social: str,
                           cobertura: float, copago: float, estado: str,
                           telefonos: list[str]) -> int:
    if estado not in ("activo", "inactivo"):
        raise ValueError("Estado de aseguradora inválido.")
    tels = list(dict.fromkeys(t.strip() for t in telefonos if t.strip()))
    if any(len(t) < 7 for t in tels):
        raise ValueError("Cada teléfono debe tener al menos 7 caracteres.")
    with db.conexion() as con:
        with con.cursor() as cur:
            cur.execute(
                "UPDATE aseguradora SET nit = %s, razon_social = %s, porcentaje_cobertura = %s, "
                "valor_copago = %s, estado = %s WHERE id_aseguradora = %s",
                (nit.strip(), razon_social.strip(), cobertura, copago, estado, id_aseguradora),
            )
            actualizado = cur.rowcount
            cur.execute("DELETE FROM aseguradora_telefono WHERE id_aseguradora = %s", (id_aseguradora,))
            for telefono in tels:
                cur.execute(
                    "INSERT INTO aseguradora_telefono (id_aseguradora, telefono_contacto) VALUES (%s, %s)",
                    (id_aseguradora, telefono),
                )
            return actualizado


def crear_medio_pago(nombre: str, descripcion: str | None = None) -> int:
    """Crea un medio de pago. Devuelve id_medio_pago."""
    return _insert_returning(
        "INSERT INTO medio_pago (nombre, descripcion) VALUES (%s, %s) RETURNING id_medio_pago",
        (nombre, descripcion),
    )


# ---------------------------------------------------------------- Servicios (escritura)
def crear_servicio(nombre: str, descripcion: str, tarifa: float,
                   categoria_nombre: str) -> int:
    """Crea un servicio adicional. Devuelve id_servicio."""
    id_categoria = _id_categoria_servicio(categoria_nombre)
    return _insert_returning(
        """
        INSERT INTO servicio_adicional
            (nombre, descripcion, tarifa_actual, estado, id_categoria_servicio)
        VALUES (%s, %s, %s, 'activo', %s) RETURNING id_servicio
        """,
        (nombre, descripcion, tarifa, id_categoria),
    )


def actualizar_servicio(id_servicio: int, nombre: str, descripcion: str,
                        tarifa: float, categoria_nombre: str) -> int:
    if tarifa <= 0:
        raise ValueError("La tarifa debe ser mayor que cero.")
    id_categoria_servicio = _id_categoria_servicio(categoria_nombre)
    return db.ejecutar(
        "UPDATE servicio_adicional SET nombre = %s, descripcion = %s, tarifa_actual = %s, "
        "id_categoria_servicio = %s WHERE id_servicio = %s",
        (nombre.strip(), descripcion.strip() or None, tarifa, id_categoria_servicio, id_servicio),
    )


def desactivar_servicio(id_servicio: int) -> int:
    return db.ejecutar("UPDATE servicio_adicional SET estado = 'inactivo' WHERE id_servicio = %s", (id_servicio,))


# ---------------------------------------------------------------- Personal (escritura)
def registrar_empleado(
    tipo_documento: str,
numero_documento: str,
nombre: str,
fecha_ingreso,
tipo_empleado: str,  # 'Médico' | 'Administrativo'
supervisor_nombre: str | None = None,
    # Medico
registro_medico: str | None = None,
consultorio: str | None = None,
especialidades: list[str] | None = None,
    # Administrativo
cargo: str | None = None,
nivel_acceso: str | None = None,
    # Usuario
username: str | None = None,
password: str | None = None,
) -> int:
    """Registra un empleado (personal + administrativo/medico + usuario opcional)."""
    p1, p2, p_a1, p_a2 = _nombre_partes(nombre)
    if not p_a1:
        raise ValueError("Ingrese al menos primer nombre y primer apellido.")

    id_supervisor = None
    if supervisor_nombre and supervisor_nombre != "—":
        id_supervisor = _id_personal_por_nombre(supervisor_nombre)

    es_medico = tipo_empleado in ("Médico", "Medico")
    nivel_db = (nivel_acceso or "recepcionista").lower()
    if nivel_db not in ("recepcionista", "administrador", "direccion"):
        raise ValueError("Nivel de acceso inválido.")

    try:
        with db.conexion() as con:
            with con.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO personal
                    (tipo_documento, numero_documento, primer_nombre, segundo_nombre,
                     primer_apellido, segundo_apellido, correo, fecha_ingreso,
                     estado_laboral, id_supervisor)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'activo', %s)
                        RETURNING id_personal
                    """,
                    (tipo_documento, numero_documento.strip(), p1, p2, p_a1, p_a2,
                     None, fecha_ingreso, id_supervisor),
                )
                id_personal = cur.fetchone()["id_personal"]

                if es_medico:
                    cur.execute(
                        """
                        INSERT INTO medico (id_personal, registro_medico, consultorio)
                        VALUES (%s, %s, %s)
                        """,
                        (id_personal, registro_medico.strip(), consultorio.strip()),
                    )
                    for esp in (especialidades or []):
                        cur.execute(
                            "SELECT id_especialidad FROM especialidad WHERE nombre = %s",
                            (esp,),
                        )
                        fila_esp = cur.fetchone()
                        if not fila_esp:
                            raise ValueError(f"Especialidad no encontrada: {esp}")
                        cur.execute(
                            """
                            INSERT INTO medico_especialidad (id_medico, id_especialidad)
                            VALUES (%s, %s)
                            """,
                            (id_personal, fila_esp["id_especialidad"]),
                        )
                else:
                    cur.execute(
                        """
                        INSERT INTO administrativo (id_personal, cargo, nivel_acceso)
                        VALUES (%s, %s, %s)
                        """,
                        (id_personal, (cargo or "Empleado").strip(), nivel_db),
                    )
                    if username and password:
                        cur.execute(
                            """
                            INSERT INTO usuario_sistema (username, password_hash, estado, id_personal)
                            VALUES (%s, %s, 'activo', %s)
                            """,
                            (username.strip(), generate_password_hash(password), id_personal),
                        )
    except Exception as exc:
        msg = str(exc)
        if "uq_personal_doc" in msg:
            raise ValueError("Ya existe un empleado registrado con ese tipo y número de documento.") from exc
        if "medico_registro_medico_key" in msg:
            raise ValueError("Ya existe un médico con ese número de registro médico.") from exc
        if "usuario_sistema_username_key" in msg:
            raise ValueError("Ese nombre de usuario ya está en uso.") from exc
        raise

    return id_personal


def actualizar_personal(id_personal: int, generales: dict, subtipo: dict,
                        telefonos: list[str], especialidades: list[int] | None = None) -> int:
    """Actualiza datos del personal, su subtipo y teléfonos/especialidades."""
    p1, p2, a1, a2 = _nombre_partes(generales["nombre"])
    if not p1 or not a1:
        raise ValueError("Ingrese al menos un nombre y un apellido.")
    tels = list(dict.fromkeys(t.strip() for t in telefonos if t.strip()))
    if any(len(t) < 7 for t in tels):
        raise ValueError("Cada teléfono debe tener al menos 7 caracteres.")
    actual = next((p for p in personal() if p["id"] == id_personal), None)
    if not actual:
        raise ValueError("No se encontró el empleado.")
    id_supervisor = generales.get("id_supervisor")
    with db.conexion() as con:
        with con.cursor() as cur:
            cur.execute(
                "UPDATE personal SET tipo_documento = %s, numero_documento = %s, "
                "primer_nombre = %s, segundo_nombre = %s, primer_apellido = %s, "
                "segundo_apellido = %s, correo = %s, fecha_ingreso = %s, id_supervisor = %s "
                "WHERE id_personal = %s",
                (generales["tipo_documento"], generales["numero_documento"], p1, p2, a1, a2,
                 generales.get("correo") or None, generales["fecha_ingreso"], id_supervisor, id_personal),
            )
            if actual["tipo"] == "Médico":
                cur.execute(
                    "UPDATE medico SET registro_medico = %s, consultorio = %s WHERE id_personal = %s",
                    (subtipo["registro_medico"], subtipo["consultorio"], id_personal),
                )
                cur.execute("DELETE FROM medico_especialidad WHERE id_medico = %s", (id_personal,))
                for id_especialidad in list(dict.fromkeys(especialidades or [])):
                    cur.execute(
                        "INSERT INTO medico_especialidad (id_medico, id_especialidad) VALUES (%s, %s)",
                        (id_personal, id_especialidad),
                    )
            else:
                cur.execute(
                    "UPDATE administrativo SET cargo = %s, nivel_acceso = %s WHERE id_personal = %s",
                    (subtipo["cargo"], subtipo["nivel_acceso"], id_personal),
                )
            cur.execute("DELETE FROM personal_telefono WHERE id_personal = %s", (id_personal,))
            for telefono in tels:
                cur.execute(
                    "INSERT INTO personal_telefono (id_personal, telefono) VALUES (%s, %s)",
                    (id_personal, telefono),
                )
            return cur.rowcount


def cambiar_estado_personal(id_personal: int, estado: str) -> int:
    if estado not in ("activo", "inactivo", "retirado"):
        raise ValueError("Estado laboral inválido.")
    return db.ejecutar(
        "UPDATE personal SET estado_laboral = %s WHERE id_personal = %s",
        (estado, id_personal),
    )


# ---------------------------------------------------------------- Horarios (escritura)
def agregar_bloque(medico_id: int, nro_bloque: int, dia_semana: str,
                   hora_inicio, hora_fin) -> int:
    """Agrega un bloque validando horas, sin solapamientos y con nro_bloque único."""
    if hora_inicio >= hora_fin:
        raise ValueError("La hora de inicio debe ser anterior a la hora de fin.")

    dia_map = {
        "Lun": "lunes", "Mar": "martes", "Mié": "miercoles", "Mie": "miercoles",
        "Jue": "jueves", "Vie": "viernes", "Sáb": "sabado", "Sab": "sabado",
        "Dom": "domingo", "miércoles": "miercoles", "sábado": "sabado",
    }
    dia = dia_map.get(dia_semana, dia_semana.lower())

    with db.conexion() as con:
        with con.cursor() as cur:
            # 1. Validar que no se solape con otro bloque activo del mismo médico ese día
            cur.execute(
                """
                SELECT hora_inicio, hora_fin
                FROM horario_medico
                WHERE id_medico = %s
                  AND dia_semana = %s
                  AND estado = 'activo'
                  AND hora_inicio < %s
                  AND hora_fin > %s
                """,
                (medico_id, dia, hora_fin, hora_inicio),
            )
            cruce = cur.fetchone()
            if cruce:
                raise ValueError(
                    f"El bloque se solapa con otro existente ({_hora_texto(cruce['hora_inicio'])}–"
                    f"{_hora_texto(cruce['hora_fin'])}) ese mismo día."
                )

            # 2. Calcular el siguiente nro_bloque seguro para no violar uq_medico_bloque
            cur.execute(
                "SELECT COALESCE(MAX(nro_bloque), 0) + 1 AS sig "
                "FROM horario_medico WHERE id_medico = %s",
                (medico_id,),
            )
            siguiente_bloque = int(cur.fetchone()["sig"])

            # 3. Insertar el nuevo bloque
            cur.execute(
                """
                INSERT INTO horario_medico
                    (id_medico, nro_bloque, dia_semana, hora_inicio, hora_fin, estado)
                VALUES (%s, %s, %s, %s, %s, 'activo')
                    RETURNING id_horario
                """,
                (medico_id, siguiente_bloque, dia, hora_inicio, hora_fin),
            )
            return int(cur.fetchone()["id_horario"])


def citas_en_bloque(id_horario: int) -> list[dict]:
    """Citas programadas a futuro que caerían dentro de un bloque de horario."""
    sql = """
          SELECT
              am.id_atencion,
              am.fecha_atencion,
              am.hora_inicio,
              pd.nombre_completo AS paciente
          FROM horario_medico hm
                   JOIN atencion_medica am ON am.id_medico = hm.id_medico
                   JOIN estado_atencion ea ON ea.id_estado = am.id_estado
                   JOIN vw_paciente_detalle pd ON pd.id_paciente = am.id_paciente
          WHERE hm.id_horario = %s
            AND ea.nombre = 'programada'
            AND am.fecha_atencion >= CURRENT_DATE
            AND (ARRAY['lunes','martes','miercoles','jueves','viernes','sabado','domingo'])[
                EXTRACT(ISODOW FROM am.fecha_atencion)::INT
              ] = hm.dia_semana
          AND am.hora_inicio < hm.hora_fin
          AND COALESCE(am.hora_fin, am.hora_inicio + INTERVAL '30 minutes') > hm.hora_inicio
          ORDER BY am.fecha_atencion, am.hora_inicio \
          """
    filas = db.consulta(sql, (id_horario,))
    return [
        {
            "id": f["id_atencion"],
            "fecha": f["fecha_atencion"],
            "hora": _hora_texto(f["hora_inicio"]),
            "paciente": f["paciente"],
        }
        for f in filas
    ]


def eliminar_bloque(id_horario: int) -> int:
    """Desactiva un bloque de horario conservando el historial. Devuelve filas afectadas."""
    return db.ejecutar(
        "UPDATE horario_medico SET estado = 'inactivo' WHERE id_horario = %s",
        (id_horario,),
    )


# ---------------------------------------------------------------- Usuarios (escritura)
def crear_usuario(id_personal: int, username: str, password: str, rol: str) -> int:
    """Crea una cuenta de usuario para un administrativo. Devuelve id_usuario.

    Valida que el personal exista y sea administrativo, actualiza su nivel de acceso
    (3FN: el rol vive en administrativo.nivel_acceso) y crea la cuenta con hash.
    """
    username = (username or "").strip()
    if not username:
        raise ValueError("El usuario es obligatorio.")
    if not password:
        raise ValueError("La contrase\u00f1a es obligatoria.")
    rol_db = {
        "Recepcionista": "recepcionista",
        "Administrador": "administrador",
        "Direcci\u00f3n": "direccion",
        "Direccion": "direccion",
    }.get(rol, (rol or "").strip().lower())
    if rol_db not in ("recepcionista", "administrador", "direccion"):
        raise ValueError("Rol inv\u00e1lido. Use Recepcionista, Administrador o Direcci\u00f3n.")

    with db.conexion() as con:
        with con.cursor() as cur:
            cur.execute(
                "SELECT id_personal, nivel_acceso FROM administrativo WHERE id_personal = %s",
                (id_personal,),
            )
            adm = cur.fetchone()
            if not adm:
                raise ValueError("El empleado seleccionado no es personal administrativo.")
            cur.execute(
                "SELECT id_usuario FROM usuario_sistema WHERE id_personal = %s",
                (id_personal,),
            )
            if cur.fetchone():
                raise ValueError("Ese empleado ya tiene una cuenta de usuario.")
            cur.execute(
                "UPDATE administrativo SET nivel_acceso = %s WHERE id_personal = %s",
                (rol_db, id_personal),
            )
            try:
                cur.execute(
                    """
                    INSERT INTO usuario_sistema (username, password_hash, estado, id_personal)
                    VALUES (%s, %s, 'activo', %s)
                    RETURNING id_usuario
                    """,
                    (username, generate_password_hash(password), id_personal),
                )
            except Exception as exc:
                msg = str(exc)
                if "usuario_sistema_username_key" in msg:
                    raise ValueError("Ese nombre de usuario ya est\u00e1 en uso.") from exc
                if "usuario_sistema_id_personal_key" in msg:
                    raise ValueError("Ese empleado ya tiene una cuenta de usuario.") from exc
                raise
            return int(cur.fetchone()["id_usuario"])


def cambiar_estado_usuario(id_usuario: int, activo: bool) -> int:
    """Activa o desactiva una cuenta de usuario. Devuelve filas afectadas."""
    estado = "activo" if activo else "inactivo"
    filas = db.ejecutar(
        "UPDATE usuario_sistema SET estado = %s WHERE id_usuario = %s",
        (estado, id_usuario),
    )
    if filas == 0:
        raise ValueError("Usuario no encontrado.")
    return filas


def conectada() -> bool:
    """True si la base de datos responde (no requiere consulta propia)."""
    return db.estado()[0]
