"""Repositorio de datos: implementacion contra la base de datos relacional.

Aqui van las consultas SQL escritas a mano (sin ORM). El contrato que debe
respetar cada funcion esta declarado en `app/data/contrato.py`.

Estado actual: las funciones de consulta se implementan en la fase de conexion
a la BD. Mientras tanto, las pantallas muestran un aviso de "sin conexion".
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from app.data import db

# ---------------------------------------------------------------- Catalogos
CIUDADES: list[str] = []
ESPECIALIDADES: list[dict] = []
TIPOS_CONSULTA: list[dict] = []
ASEGURADORAS: list[dict] = []
CONVENIOS: list[dict] = []
MEDIOS_PAGO: list[dict] = []
CATEGORIAS_SERVICIO: list[str] = []
SERVICIOS: list[dict] = []
MEDICOS: list[dict] = []
PACIENTES: list[dict] = []
CITAS_HOY: list[dict] = []
CITAS_SEMANA: list[dict] = []
TURNOS: list[dict] = []
CARGOS: list[dict] = []
FACTURAS: list[dict] = []
DEUDAS: list[dict] = []
PERSONAL: list[dict] = []
USUARIOS: list[dict] = []

INGRESOS_MENSUALES: list[tuple] = []
OCUPACION: list[tuple] = []
SERVICIOS_SOLICITADOS: list[tuple] = []
CANCELACIONES: list[tuple] = []
MOTIVOS_CANCELACION: list[tuple] = []


# ---------------------------------------------------------------- Autenticacion
def autenticar(usuario: str, clave: str) -> tuple[bool, str, dict | None]:
    """Valida credenciales contra la tabla de usuarios.

    Retorna (exito, mensaje, datos). `datos` debe traer al menos:
    {id, usuario, nombre, rol}. La contrasena se compara contra su hash
    almacenado (nunca en texto plano). Implementar con:
        fila = db.consulta_uno(
            "SELECT id_usuario, usuario, nombre, rol, clave_hash, activo "
            "FROM usuarios WHERE usuario = %s",
            (usuario,),
        )
    """
    ok, _detalle = db.estado()
    if not ok:
        return False, "Sin conexión a la base de datos. Contacte al administrador.", None
    return False, "Usuario o contraseña incorrectos.", None


def usuarios() -> list[dict]:
    """Cuentas del sistema (sin contraseñas) para la pantalla de Usuarios."""
    return USUARIOS


# ---------------------------------------------------------------- Consultas
# Cada funcion reemplaza su consulta pendiente por SQL parametrizado, por ejemplo:
#     fila = db.consulta_uno(
#         "SELECT id_paciente, nombre FROM pacientes WHERE id_paciente = %s",
#         (pid,),
#     )
def pacientes(filtro: str = "") -> list[dict]:
    return []


def paciente(pid: int) -> dict | None:
    return None


def paciente_por_doc(documento: str) -> dict | None:
    return None


def medico(mid: int) -> dict | None:
    return None


def convenio(empresa: str) -> dict | None:
    return None


def convenio_vigente(c: dict) -> bool:
    """Logica de negocio pura: no requiere SQL (el convenio ya trae sus fechas)."""
    return bool(c) and c["inicio"] <= date.today() <= c["fin"]


def costo_tipo(tipo: str) -> int:
    return next((t["costo"] for t in TIPOS_CONSULTA if t["tipo"] == tipo), 0)


def calcular_costo(p: dict, tipo: str) -> dict:
    """Base, descuento y total segun la categoria del paciente (sin SQL)."""
    base = costo_tipo(tipo)
    descuento = 0
    detalle = "Sin descuento"
    if p.get("categoria") == "Convenio":
        c = convenio(p.get("convenio", ""))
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


def disponibles(especialidad: str, fecha: date) -> list[dict]:
    return []


# ---------------------------------------------------------------- Utilidades
# Fecha y hora del sistema operativo (no se usan datos fijos de prueba).
HOY = date.today()
AHORA = datetime.now()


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


def conectada() -> bool:
    """True si la base de datos responde."""
    return db.estado()[0]
