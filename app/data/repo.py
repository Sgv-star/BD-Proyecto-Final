"""Repositorio de datos del Centro Médico «Salud Vital».

ESTADO: ESQUELETO. Las consultas SQL de este archivo se borraron para que el
equipo las escriba a mano (la guía del curso prohíbe SQL generado por IA). Aquí
solo quedan las firmas, el contrato de cada función y el código que no usa SQL
(formato de dinero y fechas, cálculo de edades y de copagos/descuentos).

Cómo completarlo: en cada función marcada con `PENDIENTE` reemplace el
`raise NotImplementedError(...)` por su consulta, usando los ayudantes de
`app.data.db` y devolviendo exactamente la estructura que describe el docstring
y `app/data/contrato.py` (las pantallas ya esperan esas claves y tipos).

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

Mientras una consulta no exista, las pantallas muestran el aviso de
`aviso_pendiente()` (en `app/ui/layout.py`) en lugar de una traza de error.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from app.data import db

from werkzeug.security import check_password_hash, generate_password_hash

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
    """Valida usuario y contraseña contra `usuario_sistema`.

    El rol se obtiene de `administrativo.nivel_acceso` (3FN: no se repite en la
    tabla de usuarios). La contraseña se compara con el hash almacenado usando
    `werkzeug.security.check_password_hash`; nunca se guarda ni se compara en
    texto plano.

    Devuelve (exito, mensaje, datos) con datos = {id, usuario, nombre, rol}.
    Si el usuario no existe o la clave no coincide: (False, "Usuario o
    contraseña incorrectos.", None). Si el estado no es 'activo', un mensaje de
    usuario inactivo.
    """
    sql = """
          SELECT
              u.id_usuario,
              u.username,
              u.password_hash,
              u.estado,
              a.nivel_acceso,
              p.estado_laboral,
              CONCAT_WS(' ', p.primer_nombre, p.segundo_nombre, p.primer_apellido, p.segundo_apellido) AS nombre
          FROM usuario_sistema u
                   JOIN administrativo a ON a.id_personal = u.id_personal
                   JOIN personal p       ON p.id_personal = a.id_personal
          WHERE u.username = %s \
          """
    fila = db.consulta_uno(sql, (usuario,))
    if not fila or not check_password_hash(fila["password_hash"], clave):
        return False, "Usuario o contraseña incorrectos.", None

    if fila["estado"] != "activo" or fila["estado_laboral"] != "activo":
        return False, "Usuario inactivo. Contacte al administrador.", None

    datos = {
        "id": fila["id_usuario"],
        "usuario": fila["username"],
        "nombre": fila["nombre"],
        "rol": ROLES[fila["nivel_acceso"]],
    }
    return True, "Bienvenido.", datos
    raise NotImplementedError("autenticar(): falta la consulta de inicio de sesión")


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
    """Claves: {id, nombre, descripcion, medicos, activa}.

    `medicos` es cuántos médicos ejercen la especialidad; debe ser 0 cuando
    ninguno la ejerce (LEFT JOIN, no INNER JOIN).
    """
    # PENDIENTE: especialidad + medico_especialidad (conteo por especialidad).
    raise NotImplementedError("especialidades(): falta la consulta de especialidades")


def tipos_consulta() -> list[dict]:
    """Claves: {id, tipo, costo, duracion}.

    `costo` sale de `tipo_consulta.costo_actual`; `duracion` de DURACION_TIPO.
    Solo los tipos con estado 'activo'.
    """
    # PENDIENTE: tipo_consulta.
    raise NotImplementedError("tipos_consulta(): falta la consulta de tipos de consulta")


def aseguradoras() -> list[dict]:
    """Claves: {id, nit, razon_social, cobertura, telefono, activa}.

    `telefono` es uno de los teléfonos de contacto (tabla `aseguradora_telefono`,
    atributo multivaluado).
    """
    # PENDIENTE: aseguradora + teléfono de aseguradora_telefono.
    raise NotImplementedError("aseguradoras(): falta la consulta de aseguradoras")


def convenios() -> list[dict]:
    """Claves: {id, empresa, nit, descuento, beneficios, inicio, fin, vigente}.

    `empresa` es la razón social de `empresa_convenio`; `vigente` lo calcula la
    vista `vw_convenio_vigente`.
    """
    # PENDIENTE: vw_convenio_vigente.
    raise NotImplementedError("convenios(): falta la consulta de convenios")


def medios_pago() -> list[dict]:
    """Claves: {id, nombre, activo}."""
    # PENDIENTE: medio_pago.
    raise NotImplementedError("medios_pago(): falta la consulta de medios de pago")


def categorias_servicio() -> list[str]:
    """Nombres de las categorías de servicios activas."""
    # PENDIENTE: categoria_servicio con estado 'activo'.
    raise NotImplementedError("categorias_servicio(): falta la consulta de categorías")


def servicios() -> list[dict]:
    """Claves: {id, nombre, categoria, tarifa, activo}.

    `categoria` es el nombre de `categoria_servicio` (JOIN, no el id).
    """
    # PENDIENTE: servicio_adicional + categoria_servicio.
    raise NotImplementedError("servicios(): falta la consulta de servicios")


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
        (f["dia_semana"].capitalize(), _hora_texto(f["hora_inicio"]), _hora_texto(f["hora_fin"]))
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
            "bloques": [(dia.capitalize(), _hora_texto(f["desde"]), _hora_texto(f["hasta"]))],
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
            p.categoria,
            pa.municipio,
            a.numero_afiliacion,
            a.tipo_afiliacion,
            a.regimen,
            aseg.razon_social AS aseguradora,
            aseg.valor_copago,
            pc.codigo_empleado,
            ec.razon_social_empresa AS convenio,
            COALESCE(tels.telefonos, ARRAY[]::text[]) AS telefonos,
            COALESCE(cods.codeudores, ARRAY[]::int[]) AS codeudores
        FROM vw_paciente_detalle p
        JOIN paciente pa ON pa.id_paciente = p.id_paciente
        LEFT JOIN afiliado a ON a.id_paciente = p.id_paciente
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
            "aseguradora": f["aseguradora"],
            "afiliacion": f["numero_afiliacion"],
            "regimen": f["regimen"],
            "tipo_afiliacion": f["tipo_afiliacion"],
            "copago": int(f["valor_copago"]) if f["valor_copago"] is not None else 0,
            "convenio": f["convenio"],
            "codigo_empleado": f["codigo_empleado"],
            "telefonos": list(f["telefonos"] or []),
            "email": f["correo"],
            "ciudad": f["municipio"],
            "codeudores": list(f["codeudores"] or []),
        })
    return salida


def pacientes(filtro: str = "") -> list[dict]:
    """Pacientes cuyo documento o nombre coincide con el filtro (vacío: todos).

    Claves: {id, nombre, documento, categoria, nacimiento}. La búsqueda por
    documento debe ignorar puntos y espacios (��1.114.567.890�� = ��1114567890��).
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
    # PENDIENTE: SELECT costo_actual WHERE nombre = %s AND estado = 'activo'.
    raise NotImplementedError("costo_tipo(): falta la consulta de la tarifa")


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


def citas_semana() -> list[dict]:
    """Citas de hoy a los próximos 7 días, las más cercanas primero."""
    return _citas_desde(HOY, HOY + timedelta(days=7))


def historial_paciente(pid: int) -> list[dict]:
    """Atenciones de un paciente (citas y turnos), la más reciente primero.

    Claves: {id, fecha, hora, tipo, medico, medico_id, estado, prioridad}.
    """
    # PENDIENTE: vw_atencion_detalle WHERE id_paciente = %s, orden descendente.
    raise NotImplementedError("historial_paciente(): falta la consulta de historial")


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
    """Cargos de servicios adicionales de los últimos 30 días (por defecto).

    Claves: {id, cita_id, servicio, categoria, cantidad, unitario, fecha}, con
    `fecha` ya formateada con `fecha_es`.
    """
    # PENDIENTE: vw_cargo_servicio_detalle con fecha_cargo >= %s.
    raise NotImplementedError("cargos(): falta la consulta de cargos")


def facturas() -> list[dict]:
    """Facturas con su paciente, los cargos de la atención y lo pagado.

    Claves: {num, id, paciente_id, fecha, consulta, descuento, servicios, estado,
    medio, cargos, pagado}. `num` va como «FAC-00001»; `medio` lista los medios
    de pago separados por coma; `cargos` son los ids de `cargos()` de la misma
    atención.
    """
    # PENDIENTE: vw_factura_detalle + atencion_medica, con los totales de pago
    # (subconsulta sobre pago).
    raise NotImplementedError("facturas(): falta la consulta de facturas")


def deudas() -> list[dict]:
    """Deudas con factura, paciente y los codeudores del titular.

    Claves: {id, paciente_id, factura, inicial, saldo, registro, vence, codeudores}.
    """
    # PENDIENTE: deuda + factura + atencion_medica, y los pacientes cuyo
    # id_codeudor sea el titular.
    raise NotImplementedError("deudas(): falta la consulta de deudas")


# ---------------------------------------------------------------- Personal
def personal() -> list[dict]:
    """Claves: {id, documento, nombre, tipo, cargo, ingreso, supervisor, nivel,
    especialidades}.

    - `tipo`: 'Médico' o 'Administrativo'.
    - `supervisor`: nombre del supervisor o '—' (relación reflexiva 1:N).
    - `nivel`: nombre del rol a partir de `nivel_acceso` (ver ROLES).
    - `especialidades`: nombres separados por coma.
    """
    sql = """
          SELECT
              p.id_personal,
              p.tipo_documento,
              p.numero_documento,
              p.nombre_completo,
              p.tipo_personal,
              p.cargo,
              p.consultorio,
              p.registro_medico,
              p.fecha_ingreso,
              p.nivel_acceso,
              COALESCE(sup.nombre_completo, '—') AS supervisor,
              COALESCE(
                      (
                          SELECT STRING_AGG(e.nombre, ', ' ORDER BY e.nombre)
                          FROM medico_especialidad me
                                   JOIN especialidad e ON e.id_especialidad = me.id_especialidad
                          WHERE me.id_medico = p.id_personal
                      ),
                      ''
              ) AS especialidades
          FROM vw_personal_detalle p
                   LEFT JOIN vw_personal_detalle sup ON sup.id_personal = p.id_supervisor
          ORDER BY p.nombre_completo \
          """
    filas = db.consulta(sql)
    salida: list[dict] = []
    for f in filas:
        es_medico = f["tipo_personal"] == "medico"
        salida.append({
            "id": f["id_personal"],
            "documento": f"{f['tipo_documento']} {f['numero_documento']}",
            "nombre": f["nombre_completo"],
            "tipo": "Médico" if es_medico else "Administrativo",
            "cargo": (f"Consultorio {f['consultorio']}" if es_medico else (f["cargo"] or "")),
            "ingreso": f["fecha_ingreso"],
            "supervisor": f["supervisor"],
            "nivel": ROLES.get(f["nivel_acceso"], "—") if not es_medico else "—",
            "especialidades": f["especialidades"],
        })
    return salida
    raise NotImplementedError("personal(): falta la consulta de personal")


def horarios() -> list[dict]:
    """Bloques de horario de cada médico.

    Claves: {id, medico_id, medico, consultorio, bloque, dia, desde, hasta,
    horas, activo}; `horas` lo calcula la vista `vw_horario_medico`.
    """
    sql = """
          SELECT
              id_horario,
              id_medico,
              nombre_medico,
              consultorio,
              nro_bloque,
              dia_semana,
              hora_inicio,
              hora_fin,
              horas_bloque,
              estado
          FROM vw_horario_medico
          ORDER BY
              nombre_medico,
              ARRAY_POSITION(
                      ARRAY['lunes','martes','miercoles','jueves','viernes','sabado','domingo'],
                      dia_semana
              ),
              hora_inicio \
          """
    filas = db.consulta(sql)
    return [
        {
            "id": f["id_horario"],
            "medico_id": f["id_medico"],
            "medico": f["nombre_medico"],
            "consultorio": f["consultorio"],
            "bloque": f["nro_bloque"],
            "dia": f["dia_semana"],
            "desde": _hora_texto(f["hora_inicio"]),
            "hasta": _hora_texto(f["hora_fin"]),
            "horas": float(f["horas_bloque"]),
            "activo": f["estado"] == "activo",
        }
        for f in filas
    ]
    raise NotImplementedError("horarios(): falta la consulta de horarios")


# ---------------------------------------------------------------- Metricas de direccion
MESES_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
            "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def ingresos_mensuales(anio: int | None = None) -> list[tuple]:
    """Por mes: (mes, número de cargos, facturado en servicios, recaudado).

    El facturado son los cargos de servicios adicionales; el recaudado, los pagos
    recibidos en el mes. Solo aparecen los meses con algún movimiento.
    """
    # PENDIENTE: dos consultas agrupadas por mes (cargo_servicio y pago) unidas
    # en Python por número de mes.
    raise NotImplementedError("ingresos_mensuales(): falta la consulta de ingresos")


def _bloques_minutos(medico_id: int) -> list[tuple[str, float]]:
    """(dia_semana, minutos) de cada bloque activo del médico."""
    # PENDIENTE: horario_medico; los minutos salen de
    # EXTRACT(EPOCH FROM (hora_fin - hora_inicio)) / 60.
    raise NotImplementedError("_bloques_minutos(): falta la consulta de bloques")


def ocupacion(desde: date | None = None, hasta: date | None = None) -> list[tuple]:
    """Por médico: (nombre, especialidad, % de ocupación o None, atendidas).

    El porcentaje es atenciones finalizadas / cupos del rango. Los cupos salen de
    los bloques de horario que el médico tiene en los días del rango; se toma 1
    cupo cada 30 minutos (convención del equipo, porque el DDL no almacena la
    duración de la cita). Un médico sin bloques devuelve None y la pantalla lo
    marca como «sin horario».
    """
    # PENDIENTE: médicos activos + conteo de atenciones finalizadas en el rango,
    # cruzado en Python con _bloques_minutos().
    raise NotImplementedError("ocupacion(): falta la consulta de ocupación")


def servicios_solicitados() -> list[tuple]:
    """Por servicio: (nombre, categoría, cantidad de cargos), los más pedidos primero.

    Deben aparecer también los servicios con 0 solicitudes (LEFT JOIN).
    """
    # PENDIENTE: servicio_adicional + categoria_servicio + cargo_servicio
    # (SUM de cantidad) agrupado por servicio.
    raise NotImplementedError("servicios_solicitados(): falta la consulta de servicios")


def cancelaciones(desde: date | None = None, hasta: date | None = None) -> list[tuple]:
    """Por especialidad: (especialidad, agendadas, canceladas) en el rango."""
    # PENDIENTE: vw_atencion_detalle con COUNT y COUNT FILTER sobre canceladas.
    raise NotImplementedError("cancelaciones(): falta la consulta de cancelaciones")


def motivos_cancelacion(desde: date | None = None, hasta: date | None = None) -> list[tuple]:
    """(motivo, cantidad) de las atenciones canceladas en el rango.

    Las canceladas sin motivo se agrupan como «Sin motivo registrado».
    """
    # PENDIENTE: vw_atencion_detalle filtrando estado 'cancelada'.
    raise NotImplementedError("motivos_cancelacion(): falta la consulta de motivos")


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
def cargar_servicio(atencion_id: int, servicio_nombre: str, cantidad: int,
                    valor_unitario: float | None = None) -> int:
    """Registra un cargo de servicio adicional a una atencion. Devuelve numero_cargo."""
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
    id_medio = _id_medio_pago_por_nombre(medio_pago_nombre)
    with db.conexion() as con:
        with con.cursor() as cur:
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
            # Recalcular pagado total y estado
            cur.execute(
                "SELECT COALESCE(SUM(valor_pagado), 0) AS total_pagado FROM pago WHERE numero_factura = %s",
                (numero_factura,),
            )
            total_pagado = float(cur.fetchone()["total_pagado"])
            cur.execute(
                "SELECT valor_consulta - valor_descuento + total_servicios AS total FROM factura WHERE numero_factura = %s",
                (numero_factura,),
            )
            total = float(cur.fetchone()["total"])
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
    return numero_pago


# ---------------------------------------------------------------- Deudas (escritura)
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


# ---------------------------------------------------------------- Catalogos (escritura)
def crear_especialidad(nombre: str, descripcion: str) -> int:
    """Crea una especialidad. Devuelve id_especialidad."""
    return _insert_returning(
        "INSERT INTO especialidad (nombre, descripcion) VALUES (%s, %s) RETURNING id_especialidad",
        (nombre, descripcion),
    )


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
