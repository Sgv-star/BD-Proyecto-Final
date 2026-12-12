"""Capa de datos.

Las pantallas importan `from app.data import repo as d` y nunca escriben SQL.
`repo` implementa el contrato definido en `contrato.py`; `db` concentra la
conexion al RDBMS (PostgreSQL).
"""

from app.data import db  # noqa: F401
from app.data import repo  # noqa: F401

__all__ = ["db", "repo"]
