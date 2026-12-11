import os
from flask import Flask, render_template
from dotenv import load_dotenv


def create_app():
    load_dotenv()
    app = Flask(__name__)
    app.secret_key = os.getenv("FLASK_SECRET_KEY", "salud-vital-dev-key")

    from app.routes.auth_routes import auth_bp
    from app.routes.admin_routes import admin_bp
    from app.routes.reportes_routes import reportes_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(reportes_bp, url_prefix="/reportes")

    @app.errorhandler(403)
    def forbidden(_):
        return (
            "<h3>403 - Acceso denegado</h3>"
            "<p>Tu perfil no tiene permisos para realizar esta operación.</p>"
            "<a href='/'>Volver al inicio</a>",
            403,
        )

    return app
