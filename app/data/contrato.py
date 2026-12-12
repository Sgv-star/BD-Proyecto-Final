"""Especificacion de la capa de datos.

Este archivo define el CONTRATO que el frontend espera. Ninguna pantalla usa
SQL directamente: todas importan `from app.data import repo as d`.

Para conectar la base de datos:
1. Escribir el DDL en `db/schema.sql` y ajustar las credenciales (ver
   `app/data/db.py`).
2. Implementar cada funcion de abajo en `app/data/repo.py` con SQL
   parametrizado escrito a mano (sin ORM).
3. Mantener los mismos nombres, parametros y estructura de retorno.

Reglas de estilo de datos:
- Las listas de catalogos son `list[dict]` con las claves indicadas.
- Los importes son `int` en pesos colombianos (sin decimales).
- Las fechas son `datetime.date`; las horas de cita, texto "HH:MM".
"""

from __future__ import annotations

from datetime import date

# ---------------------------------------------------------------- Catalogos
CIUDADES: list[str]
ESPECIALIDADES: list[dict]        # {id, nombre, descripcion, medicos, activa}
TIPOS_CONSULTA: list[dict]        # {id, tipo, costo, duracion}
ASEGURADORAS: list[dict]          # {id, nit, razon_social, cobertura, telefono, activa}
CONVENIOS: list[dict]             # {id, empresa, nit, descuento, beneficios, inicio, fin, vigente}
MEDIOS_PAGO: list[dict]           # {id, nombre, activo}
CATEGORIAS_SERVICIO: list[str]
SERVICIOS: list[dict]             # {id, nombre, categoria, tarifa, activo}

MEDICOS: list[dict]               # {id, nombre, especialidad, consultorio, registro, activo, bloques}
PACIENTES: list[dict]             # ver `paciente()`
CITAS_HOY: list[dict]             # {id, hora, paciente_id, medico_id, tipo, estado, canal, llegada}
CITAS_SEMANA: list[dict]          # igual + {fecha, motivo}
TURNOS: list[dict]                # {num, paciente_id, prioridad, estado, hora}
CARGOS: list[dict]                # {id, cita_id, servicio, categoria, cantidad, unitario, fecha}
FACTURAS: list[dict]              # {num, paciente_id, fecha, consulta, descuento, servicios, estado, medio, cargos, pagado}
DEUDAS: list[dict]                # {id, paciente_id, factura, inicial, saldo, registro, vence, codeudores}
PERSONAL: list[dict]              # {id, documento, nombre, tipo, cargo, ingreso, supervisor, nivel, especialidades}
USUARIOS: list[dict]              # {id, usuario, nombre, rol, activo}  (sin contraseña)

# Metricas de direccion
INGRESOS_MENSUALES: list[tuple]   # (mes, cantidad_cargos, facturado, recaudado)
OCUPACION: list[tuple]            # (medico, especialidad, porcentaje|None, atenciones)
SERVICIOS_SOLICITADOS: list[tuple]  # (servicio, categoria, cantidad)
CANCELACIONES: list[tuple]        # (especialidad, agendadas, canceladas)
MOTIVOS_CANCELACION: list[tuple]  # (motivo, cantidad)


# ---------------------------------------------------------------- Consultas
def pacientes(filtro: str = "") -> list[dict]:
    """Pacientes que coinciden con documento o nombre. Retorna [] si no hay filtro vacio."""


def paciente(pid: int) -> dict | None:
    """Un paciente. Claves: id, tipo_doc, documento, nombre, nacimiento, genero,
    categoria ('Afiliado' | 'Particular' | 'Convenio'), aseguradora, afiliacion,
    regimen, tipo_afiliacion, copago, convenio, codigo_empleado, telefonos,
    email, ciudad."""


def paciente_por_doc(documento: str) -> dict | None:
    """Busca por documento ignorando puntos y espacios."""


def medico(mid: int) -> dict | None:
    """Un medico con sus bloques de horario [(dia, desde, hasta)]."""


def convenio(empresa: str) -> dict | None:
    """Convenio por empresa."""


def convenio_vigente(c: dict) -> bool:
    """True si el convenio cubre la fecha actual."""


def costo_tipo(tipo: str) -> int:
    """Tarifa base de un tipo de consulta ('General', 'Especializada', ...)."""


def calcular_costo(p: dict, tipo: str) -> dict:
    """Costo de la consulta segun la categoria del paciente.
    Retorna {base, descuento, total, detalle}."""


def disponibles(especialidad: str, fecha: date) -> list[dict]:
    """Medicos activos de la especialidad con horario el dia indicado."""


def slots_del_dia(fecha: date, duracion: int = 20) -> list[str]:
    """Horarios de la jornada del centro ('07:00'...'17:40')."""


# ---------------------------------------------------------------- Utilidades
def dinero(valor: float) -> str:
    """Formato monetario colombiano: 65000 -> '$65.000'."""


def fecha_es(d: date) -> str:
    """'vie 11 dic'."""


def fecha_larga(d: date) -> str:
    """'Viernes 11 de diciembre'."""


def edad(nacimiento: date) -> int:
    """Edad en anios."""
