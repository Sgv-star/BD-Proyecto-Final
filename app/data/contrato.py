"""Especificacion de la capa de datos.

Este archivo documenta el CONTRATO que cumplen las funciones de `app/data/repo.py`.
Ninguna pantalla usa SQL directamente: todas importan `from app.data import repo as d`.

Estado: implementado contra PostgreSQL 15+ (probado en PostgreSQL 18) con SQL
escrito a mano en `repo.py` y las vistas de `sql/02_vistas.sql`.

Reglas de estilo de datos:
- Las listas son `list[dict]` con las claves indicadas; las metricas, `list[tuple]`.
- Los importes son `int` en pesos colombianos (sin decimales).
- Las fechas son `datetime.date`; las horas de cita, texto "HH:MM".
- Los estados de atencion se muestran como: "por llegar", "en espera", "en curso",
  "finalizada", "cancelada".
"""

from __future__ import annotations

from datetime import date

# ---------------------------------------------------------------- Constantes
HOY: date
AHORA: object
CIUDADES: list[str]              # municipios de procedencia
ROLES: dict[str, str]            # nivel_acceso -> nombre visible del rol
DIAS_ES: list[str]               # "lunes".. "domingo", como en horario_medico
MESES_ES: list[str]              # "enero".. "diciembre"
DURACION_TIPO: dict[str, int]    # minutos por tipo de consulta

# ---------------------------------------------------------------- Autenticacion
def autenticar(usuario: str, clave: str) -> tuple[bool, str, dict | None]:
    """Valida contra `usuario_sistema` (hash scrypt de Werkzeug).

    El rol sale de `administrativo.nivel_acceso`. Retorna (exito, mensaje,
    {id, usuario, nombre, rol}).
    """


def usuarios() -> list[dict]:
    """Cuentas del sistema (sin contraseña): {id, usuario, nombre, rol, activo}."""


# ---------------------------------------------------------------- Catalogos
def especialidades() -> list[dict]:
    """{id, nombre, descripcion, medicos, activa}."""


def tipos_consulta() -> list[dict]:
    """{id, tipo, costo, duracion} de los tipos activos."""


def aseguradoras() -> list[dict]:
    """{id, nit, razon_social, cobertura, copago, telefonos, activa}."""


def convenios() -> list[dict]:
    """{id, empresa, nit, descuento, beneficios, inicio, fin, vigente}."""


def medios_pago() -> list[dict]:
    """{id, nombre, activo}."""


def categorias_servicio() -> list[str]:
    """Nombres de las categorias de servicios activas."""


def servicios() -> list[dict]:
    """{id, nombre, descripcion, categoria, tarifa, activo}."""


# ---------------------------------------------------------------- Medicos
def medico(mid: int) -> dict | None:
    """{id, nombre, especialidad, consultorio, registro, activo, bloques}."""


def disponibles(especialidad: str, fecha: date) -> list[dict]:
    """{id, nombre, consultorio, bloques} de los medicos que atienden ese dia."""


def horarios() -> list[dict]:
    """Bloques semanales: {id, medico_id, medico, consultorio, bloque, dia,
    desde, hasta, horas, activo}."""


# ---------------------------------------------------------------- Pacientes
def pacientes(filtro: str = "") -> list[dict]:
    """Si `filtro` esta vacio, todos los pacientes; si no, los que coinciden por
    documento o nombre: {id, nombre, documento, categoria, nacimiento}."""


def paciente(pid: int) -> dict | None:
    """{id, tipo_doc, documento, nombre, nacimiento, genero, categoria
    ('Afiliado' | 'Particular' | 'Convenio'), aseguradora, afiliacion, regimen,
    tipo_afiliacion, copago, convenio, codigo_empleado, telefonos, email, ciudad,
    codeudores}."""


def paciente_por_doc(documento: str) -> dict | None:
    """Busca por documento exacto ignorando puntos y espacios."""


def actualizar_paciente(id_paciente: int, generales: dict, categoria: dict,
                        telefonos: list[str]) -> None:
    """Actualiza datos generales, subtipo vigente y teléfonos del paciente."""


def eliminar_paciente(id_paciente: int) -> None:
    """Elimina solo pacientes sin atenciones médicas ni codeudores vinculados."""


def actualizar_aseguradora(id_aseguradora: int, nit: str, razon_social: str,
                           cobertura: float, copago: float, estado: str,
                           telefonos: list[str]) -> int:
    """Actualiza datos y teléfonos de una aseguradora."""


def actualizar_especialidad(id_especialidad: int, nombre: str, descripcion: str, estado: str) -> int:
    """Actualiza nombre, descripción y estado de especialidad."""


def desactivar_especialidad(id_especialidad: int) -> int:
    """Desactiva una especialidad conservando asociaciones históricas."""


def actualizar_servicio(id_servicio: int, nombre: str, descripcion: str,
                        tarifa: float, categoria_nombre: str) -> int:
    """Actualiza datos de un servicio adicional."""


def desactivar_servicio(id_servicio: int) -> int:
    """Desactiva un servicio conservando sus cargos históricos."""


# ---------------------------------------------------------------- Convenios y costos
def convenio(empresa: str) -> dict | None:
    """Convenio por razon social de la empresa."""


def convenio_vigente(c: dict) -> bool:
    """True si el convenio cubre la fecha actual (`vw_convenio_vigente.vigente`)."""


def costo_tipo(tipo: str) -> int:
    """Tarifa vigente del tipo de consulta (`tipo_consulta.costo_actual`)."""


def calcular_costo(p: dict, tipo: str) -> dict:
    """Costo segun la categoria del paciente: {base, descuento, total, detalle}.

    Convenio vigente: descuento del porcentaje. Convenio vencido: sin descuento.
    Afiliado: paga el copago de su aseguradora. Particular: valor total.
    """


def actualizar_convenio(id_convenio: int, nit_empresa: str, razon_social_empresa: str,
                        porcentaje_descuento: float, beneficios: str,
                        fecha_inicio, fecha_fin, id_administrativo: int) -> int:
    """Actualiza razón social y condiciones del convenio."""


def desactivar_convenio(id_convenio: int) -> int:
    """Desactiva el convenio y conserva sus asociaciones."""


# ---------------------------------------------------------------- Atenciones
def citas_hoy() -> list[dict]:
    """Atenciones de hoy (citas y turnos): {id, fecha, hora, paciente_id, paciente,
    documento, medico_id, medico, tipo, especialidad, estado, canal, llegada, motivo}."""


def atenciones_sin_factura(desde: date | None = None) -> list[dict]:
    """Atenciones en curso/finalizadas sin factura desde una fecha hasta hoy."""


def citas_semana() -> list[dict]:
    """Citas de hoy a los proximos 7 dias, con las mismas claves."""


def historial_paciente(pid: int) -> list[dict]:
    """Atenciones del paciente, la mas reciente primero: {id, fecha, hora, tipo,
    medico, medico_id, estado, prioridad}."""


def turnos() -> list[dict]:
    """Cola de espera de hoy: {id, num, paciente_id, prioridad, estado, hora}."""


# ---------------------------------------------------------------- Facturacion
def cargos() -> list[dict]:
    """Cargos de servicios de los ultimos 30 dias: {id, cita_id, servicio,
    categoria, cantidad, unitario, fecha}."""


def cargar_servicio(atencion_id: int, servicio_nombre: str, cantidad: int,
                    valor_unitario: float | None = None,
                    fecha_atencion: date | None = None) -> int:
    """Agrega servicio solo a una atención en curso sin factura."""


def facturas() -> list[dict]:
    """{num, id, atencion_id, paciente_id, fecha, consulta, descuento, servicios, estado,
    medio, cargos, pagado}."""


def generar_factura(atencion_id: int, fecha_atencion: date | None = None) -> int:
    """Finaliza una atención en curso y devuelve el numero_factura generado."""


def deudas() -> list[dict]:
    """{id, numero_factura, paciente_id, factura, inicial, saldo, registro, vence, codeudores}."""


def registrar_deuda(numero_factura: int, saldo_pendiente: float, fecha_vencimiento) -> int:
    """Crea una deuda por el saldo pendiente y devuelve id_deuda."""


# ---------------------------------------------------------------- Personal
def personal() -> list[dict]:
    """{id, documento, nombre, tipo, cargo, ingreso, supervisor, nivel,
    especialidades, tipo_doc, numero_documento, correo, supervisor_id,
    estado_laboral, consultorio, registro_medico, telefonos}."""


def actualizar_personal(id_personal: int, generales: dict, subtipo: dict,
                        telefonos: list[str], especialidades: list[int] | None = None) -> int:
    """Actualiza personal, su subtipo, teléfonos y especialidades."""


def cambiar_estado_personal(id_personal: int, estado: str) -> int:
    """Cambia el estado laboral sin borrar el historial del empleado."""


# ---------------------------------------------------------------- Direccion
def ingresos_mensuales(anio: int | None = None) -> list[tuple]:
    """(mes, cantidad_cargos, facturado_en_servicios, recaudado_por_facturas)."""


def ocupacion(desde: date | None = None, hasta: date | None = None) -> list[tuple]:
    """(medico, especialidad, porcentaje|None si no tiene horario, atendidas)."""


def servicios_solicitados() -> list[tuple]:
    """(servicio, categoria, cantidad) ordenado de mayor a menor."""


def cancelaciones(desde: date | None = None, hasta: date | None = None) -> list[tuple]:
    """(especialidad, agendadas, canceladas)."""


def motivos_cancelacion(desde: date | None = None, hasta: date | None = None) -> list[tuple]:
    """(motivo, cantidad)."""


# ---------------------------------------------------------------- Utilidades
def dinero(valor: float) -> str:
    """Formato monetario colombiano: 65000 -> '$65.000'."""


def fecha_es(d: date) -> str:
    """'vie 11 dic'."""


def fecha_larga(d: date) -> str:
    """'Viernes 11 de diciembre'."""


def edad(nacimiento: date) -> int:
    """Edad en anios."""


def slots_del_dia(fecha: date, duracion: int = 20) -> list[str]:
    """Horarios de la jornada del centro ('07:00'...'17:40')."""


def conectada() -> bool:
    """True si la base de datos responde."""
