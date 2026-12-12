"""Conexion a la base de datos relacional.

Unico lugar que conoce el motor y las credenciales. El resto de la aplicacion
solo usa `consulta()` / `ejecutar()`. No se usa ORM ni SQL generado: las
sentencias deben escribirse a mano en `app/data/repo.py`.

Motor previsto: PostgreSQL 15+ (driver `psycopg`). Para cambiar de motor basta
con ajustar `_conectar()` y el marcador de parametros.
"""

from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator, Sequence


def _cargar_env() -> None:
    """Lee el archivo `.env` de la raiz del proyecto, si existe.

    Formato: una variable por linea (`CLAVE=valor`); las lineas vacias y las que
    empiezan por `#` se ignoran. Las variables ya definidas en el sistema operativo
    tienen prioridad.
    """
    archivo = Path(__file__).resolve().parents[2] / ".env"
    if not archivo.exists():
        return
    for linea in archivo.read_text(encoding="utf-8").splitlines():
        texto = linea.strip()
        if not texto or texto.startswith("#") or "=" not in texto:
            continue
        clave, valor = texto.split("=", 1)
        os.environ.setdefault(clave.strip(), valor.strip().strip("'\""))


_cargar_env()

# ---------------------------------------------------------------- Configuracion
# Lee variables de entorno (o el archivo `.env` de la raiz):
#   DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "salud_vital")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")

# Marcador de parametros del motor (psycopg usa "%s").
PARAM = "%s"


class BaseDatosNoDisponible(RuntimeError):
    """La aplicación no puede conectarse al RDBMS."""


def _conectar():
    """Abre una conexion nueva. Import perezoso: el resto de la app no depende del driver."""
    try:
        import psycopg
        from psycopg.rows import dict_row
    except ImportError as exc:  # pragma: no cover - depende del entorno
        raise BaseDatosNoDisponible(
            "Falta el controlador de PostgreSQL. Instale las dependencias con "
            "`pip install -r requirements.txt`."
        ) from exc

    try:
        return psycopg.connect(
            host=DB_HOST,
            port=DB_PORT,
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            row_factory=dict_row,
            connect_timeout=5,
        )
    except Exception as exc:
        raise BaseDatosNoDisponible(
            f"No se pudo conectar a la base de datos «{DB_NAME}» en {DB_HOST}:{DB_PORT}. "
            "Verifique que el servidor esté en ejecución y que las credenciales "
            "sean correctas."
        ) from exc


@contextmanager
def conexion() -> Iterator[Any]:
    """Contexto de conexion: confirma al salir sin errores, revierte si falla."""
    con = _conectar()
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def consulta(sql: str, params: Sequence[Any] = ()) -> list[dict]:
    """Ejecuta un SELECT y devuelve las filas como diccionarios."""
    with conexion() as con:
        with con.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()


def consulta_uno(sql: str, params: Sequence[Any] = ()) -> dict | None:
    """Ejecuta un SELECT y devuelve la primera fila (o None)."""
    filas = consulta(sql, params)
    return filas[0] if filas else None


def ejecutar(sql: str, params: Sequence[Any] = ()) -> int:
    """Ejecuta un INSERT/UPDATE/DELETE y devuelve el numero de filas afectadas."""
    with conexion() as con:
        with con.cursor() as cur:
            cur.execute(sql, params)
            return cur.rowcount


def estado() -> tuple[bool, str]:
    """Comprueba la conexion sin lanzar excepciones. Devuelve (conectada, mensaje)."""
    try:
        consulta_uno("SELECT 1 AS ok")
        return True, f"{DB_NAME} @ {DB_HOST}:{DB_PORT}"
    except BaseDatosNoDisponible as exc:
        return False, str(exc)
    except Exception as exc:  # error de la propia consulta
        return False, f"Error de la base de datos: {exc}"
