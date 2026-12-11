from datetime import date, timedelta
from flask import Blueprint, render_template, request, flash
from app.auth import requiere_rol
from app.repositories import reportes_repo as repo

reportes_bp = Blueprint("reportes", __name__)


def _rango_fechas_por_defecto():
    hoy = date.today()
    return (hoy - timedelta(days=30)).isoformat(), hoy.isoformat()


@reportes_bp.route("/ocupacion")
@requiere_rol("direccion")
def ocupacion():
    f_ini_def, f_fin_def = _rango_fechas_por_defecto()
    fecha_inicio = request.args.get("fecha_inicio", f_ini_def)
    fecha_fin = request.args.get("fecha_fin", f_fin_def)
    esp_raw = request.args.get("id_especialidad", "").strip()
    id_especialidad = int(esp_raw) if esp_raw.isdigit() else None

    filas = []
    if fecha_fin < fecha_inicio:
        flash("La fecha final no puede ser anterior a la fecha inicial.", "danger")
    else:
        filas = repo.reporte_ocupacion_medicos(fecha_inicio, fecha_fin, id_especialidad)

    return render_template(
        "reportes/ocupacion.html",
        filas=filas,
        especialidades=repo.listar_especialidades_filtro(),
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        id_especialidad=id_especialidad,
    )


@reportes_bp.route("/cancelacion")
@requiere_rol("direccion")
def cancelacion():
    f_ini_def, f_fin_def = _rango_fechas_por_defecto()
    fecha_inicio = request.args.get("fecha_inicio", f_ini_def)
    fecha_fin = request.args.get("fecha_fin", f_fin_def)
    agrupar_por = request.args.get("agrupar_por", "general")

    tasas, motivos = [], []
    if fecha_fin < fecha_inicio:
        flash("La fecha final no puede ser anterior a la fecha inicial.", "danger")
    else:
        tasas, motivos = repo.reporte_tasa_cancelacion(fecha_inicio, fecha_fin, agrupar_por)

    return render_template(
        "reportes/cancelacion.html",
        tasas=tasas,
        motivos=motivos,
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        agrupar_por=agrupar_por,
    )
