from functools import wraps
from flask import session, redirect, url_for, flash, abort


def login_requerido(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "usuario" not in session:
            flash("Debes iniciar sesión para continuar.", "warning")
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated


def requiere_rol(*roles_permitidos):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            usuario = session.get("usuario")
            if not usuario:
                flash("Debes iniciar sesión para continuar.", "warning")
                return redirect(url_for("auth.login"))
            if usuario.get("rol") not in roles_permitidos:
                abort(403)
            return f(*args, **kwargs)
        return decorated
    return decorator
