from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash
from app.db import get_cursor
from app.auth import login_requerido

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        sql = """
            SELECT u.id_usuario, u.username, u.password_hash, u.estado AS estado_usuario,
                   p.id_personal, p.estado_laboral,
                   CONCAT_WS(' ', p.primer_nombre, p.primer_apellido) AS nombre_completo,
                   a.nivel_acceso AS rol
            FROM usuario_sistema u
            JOIN administrativo a ON a.id_personal = u.id_personal
            JOIN personal p ON p.id_personal = a.id_personal
            WHERE u.username = %s;
        """
        with get_cursor() as cur:
            cur.execute(sql, (username,))
            user = cur.fetchone()

        if not user or not check_password_hash(user["password_hash"], password):
            flash("Usuario o contraseña incorrectos.", "danger")
            return render_template("login.html")

        if user["estado_usuario"] != "activo" or user["estado_laboral"] != "activo":
            flash("Acceso denegado: el usuario o empleado se encuentra inactivo.", "danger")
            return render_template("login.html")

        session["usuario"] = {
            "id_usuario": user["id_usuario"],
            "id_personal": user["id_personal"],
            "username": user["username"],
            "nombre": user["nombre_completo"],
            "rol": user["rol"],
        }
        return redirect(url_for("auth.dashboard"))

    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada correctamente.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/")
@login_requerido
def dashboard():
    return render_template("dashboard.html")
