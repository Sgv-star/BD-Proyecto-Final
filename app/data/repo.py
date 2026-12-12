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
    # PENDIENTE: SELECT de `usuario_sistema` junto con `administrativo` y
    # `vw_personal_detalle`, filtrando por `username = %s`, y la comparación del
    # hash con `check_password_hash`.
    raise NotImplementedError("autenticar(): falta la consulta de inicio de sesión")


def usuarios() -> list[dict]:
    """Cuentas del sistema (sin contraseñas) para la pantalla de Usuarios.

    Claves: {id, usuario, nombre, rol, activo}.
    """
    # PENDIENTE: usuario_sistema + administrativo + vw_personal_detalle,
    # ordenado por username.
    raise NotImplementedError("usuarios(): falta la consulta de cuentas")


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
    # PENDIENTE: horario_medico WHERE id_medico = %s AND estado = 'activo'.
    raise NotImplementedError("_bloques_de(): falta la consulta de bloques")


def _medicos() -> list[dict]:
    """Claves: {id, nombre, especialidad, consultorio, registro, activo, bloques}.

    `bloques` es el resultado de `_bloques_de()`; `especialidad` puede ir vacía
    si el médico no tiene especialidad asignada.
    """
    # PENDIENTE: vw_personal_detalle (tipo_personal = 'medico') + especialidad.
    raise NotImplementedError("_medicos(): falta la consulta de médicos")


def medico(mid: int) -> dict | None:
    return next((m for m in _medicos() if m["id"] == mid), None)


def disponibles(especialidad: str, fecha: date) -> list[dict]:
    """Médicos activos de la especialidad con un bloque de horario ese día.

    Claves: {id, nombre, consultorio, bloques}; `bloques` trae un solo bloque con
    la primera hora de inicio y la última de fin del día consultado. Sin médicos,
    la lista va vacía y la pantalla muestra «Sin médicos disponibles».
    """
    # PENDIENTE: vw_personal_detalle + horario_medico + medico_especialidad +
    # especialidad, filtrando por nombre de especialidad y dia_semana.
    raise NotImplementedError("disponibles(): falta la consulta de disponibilidad")


# ---------------------------------------------------------------- Pacientes
def _pacientes_detalle() -> list[dict]:
    """Pacientes con su cobertura (afiliado, convenio o particular).

    Claves: {id, tipo_doc, documento, nombre, nacimiento, genero, categoria,
    aseguradora, afiliacion, regimen, tipo_afiliacion, copago, convenio,
    codigo_empleado, telefonos, email, ciudad, codeudores}.

    Notas del modelo:
    - `vw_paciente_detalle` no trae el municipio: se lee de `paciente`.
    - La categoría se deduce de la jerarquía: fila en `afiliado` -> Afiliado,
      fila en `paciente_convenio` -> Convenio, si no -> Particular.
    - `telefonos` es una lista (tabla `paciente_telefono`).
    - `codeudores` son los ids de los pacientes cuyo `id_codeudor` apunta a este.
    """
    # PENDIENTE: vw_paciente_detalle + paciente + afiliado/aseguradora +
    # paciente_convenio/convenio/empresa_convenio, más paciente_telefono.
    raise NotImplementedError("_pacientes_detalle(): falta la consulta de pacientes")


def pacientes(filtro: str = "") -> list[dict]:
    """Pacientes cuyo documento o nombre coincide con el filtro (vacío: todos).

    Claves: {id, nombre, documento, categoria, nacimiento}. La búsqueda por
    documento debe ignorar puntos y espacios («1.114.567.890» = «1114567890»).
    """
    if not filtro.strip():
        return _pacientes_detalle()
    # PENDIENTE: SELECT con LIKE sobre el documento normalizado y el nombre.
    raise NotImplementedError("pacientes(): falta la consulta de búsqueda")


def paciente(pid: int) -> dict | None:
    return next((p for p in _pacientes_detalle() if p["id"] == pid), None)


def paciente_por_doc(documento: str) -> dict | None:
    """Busca por documento exacto, ignorando puntos y espacios."""
    limpio = (documento or "").replace(".", "").replace(" ", "")
    if not limpio:
        return None
    # PENDIENTE: SELECT del id_paciente por documento normalizado y devolver
    # `paciente(id)`; si no existe, None.
    raise NotImplementedError("paciente_por_doc(): falta la consulta por documento")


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
    """Atenciones del rango, con paciente y médico ya incluidos.

    Claves: {id, fecha, hora, paciente_id, paciente, documento, medico_id, medico,
    tipo, especialidad, estado, canal, llegada, motivo}.

    - `estado`: 'por llegar' cuando en la tabla está 'programada'; el resto tal cual.
    - `canal`: capitalizado ('Telefono', 'Presencial', ...).
    - `llegada`: hora de llegada si ya se registró, '' si no.
    - `solo_citas=True` excluye los turnos sin cita.
    """
    # PENDIENTE: vw_agenda_del_dia con fecha_atencion BETWEEN %s AND %s
    # (y tipo_atencion = 'cita' cuando solo_citas).
    raise NotImplementedError("_citas_desde(): falta la consulta de la agenda")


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
    """Cola de espera de hoy: turnos sin cita.

    Claves: {id, num, paciente_id, prioridad, estado, hora}. Los urgentes van
    primero (prioridad 'Alta').
    """
    # PENDIENTE: turno + vw_atencion_detalle para el estado y el paciente.
    raise NotImplementedError("turnos(): falta la consulta de turnos")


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
    # PENDIENTE: vw_personal_detalle con autounión para el supervisor y las
    # especialidades del médico.
    raise NotImplementedError("personal(): falta la consulta de personal")


def horarios() -> list[dict]:
    """Bloques de horario de cada médico.

    Claves: {id, medico_id, medico, consultorio, bloque, dia, desde, hasta,
    horas, activo}; `horas` lo calcula la vista `vw_horario_medico`.
    """
    # PENDIENTE: vw_horario_medico.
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


def conectada() -> bool:
    """True si la base de datos responde (no requiere consulta propia)."""
    return db.estado()[0]
