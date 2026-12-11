from datetime import date
from decimal import Decimal, InvalidOperation
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
import psycopg2
from app.auth import requiere_rol
from app.repositories import admin_repo as repo

admin_bp = Blueprint("admin", __name__)


def _parse_decimal(valor):
    if valor is None or str(valor).strip() == "":
        raise ValueError("El valor numérico es obligatorio.")
    try:
        return Decimal(str(valor).strip())
    except InvalidOperation:
        raise ValueError("Formato numérico inválido.")


# -------------------- H16: TARIFAS --------------------
@admin_bp.route("/tarifas", methods=["GET", "POST"])
@requiere_rol("administrador")
def tarifas():
    if request.method == "POST":
        try:
            id_consulta = int(request.form["id_consulta"])
            nuevo_costo = _parse_decimal(request.form.get("costo_actual"))
            if nuevo_costo <= 0:
                raise ValueError("El costo de la consulta debe ser mayor que cero.")
            repo.actualizar_tarifa_consulta(
                id_consulta, nuevo_costo, session["usuario"]["id_personal"]
            )
            flash("Tarifa actualizada y registrada en historial (fija_tarifa).", "success")
        except (ValueError, KeyError) as e:
            flash(str(e), "danger")
        return redirect(url_for("admin.tarifas"))

    return render_template(
        "admin/tarifas.html",
        tipos=repo.listar_tipos_consulta(),
        historial=repo.historial_tarifas(),
    )


# -------------------- H17: CONVENIOS --------------------
@admin_bp.route("/convenios", methods=["GET", "POST"])
@requiere_rol("administrador")
def convenios():
    if request.method == "POST":
        accion = request.form.get("accion")
        id_admin = session["usuario"]["id_personal"]
        try:
            if accion in ("crear", "editar"):
                descuento = _parse_decimal(request.form.get("porcentaje_descuento"))
                if descuento < 0 or descuento > 100:
                    raise ValueError("El descuento debe estar entre 0 y 100.")
                beneficios = request.form.get("beneficios", "").strip()
                if not beneficios:
                    raise ValueError("Los beneficios son obligatorios.")
                f_ini = date.fromisoformat(request.form["fecha_inicio"])
                f_fin = date.fromisoformat(request.form["fecha_fin"])
                if f_fin < f_ini:
                    raise ValueError("La fecha de fin no puede ser anterior a la fecha de inicio.")

                if accion == "crear":
                    nit = request.form.get("nit_empresa", "").strip()
                    razon = request.form.get("razon_social_empresa", "").strip()
                    if not nit or not razon:
                        raise ValueError("NIT y razón social de la empresa son obligatorios.")
                    repo.crear_convenio(nit, razon, descuento, beneficios, f_ini, f_fin, id_admin)
                    flash("Convenio creado correctamente.", "success")
                else:
                    repo.editar_convenio(int(request.form["id_convenio"]), descuento, beneficios, f_ini, f_fin, id_admin)
                    flash("Convenio actualizado correctamente.", "success")

            elif accion == "eliminar":
                res, en_uso = repo.eliminar_o_desactivar_convenio(int(request.form["id_convenio"]))
                if en_uso:
                    flash("El convenio tiene pacientes asociados: no se eliminó, se desactivó.", "warning")
                else:
                    flash("Convenio eliminado correctamente.", "success")

            elif accion == "estado":
                repo.cambiar_estado_convenio(int(request.form["id_convenio"]), request.form["nuevo_estado"])
                flash("Estado del convenio actualizado.", "success")
        except (ValueError, KeyError, psycopg2.Error) as e:
            flash(f"Error en convenio: {e}", "danger")
        return redirect(url_for("admin.convenios"))

    return render_template("admin/convenios.html", convenios=repo.listar_convenios())


# -------------------- H18: ESPECIALIDADES --------------------
@admin_bp.route("/especialidades", methods=["GET", "POST"])
@requiere_rol("administrador")
def especialidades():
    if request.method == "POST":
        accion = request.form.get("accion")
        try:
            if accion == "crear":
                nombre = request.form.get("nombre", "").strip()
                if not nombre:
                    raise ValueError("El nombre de la especialidad es obligatorio.")
                repo.crear_especialidad(nombre, request.form.get("descripcion", "").strip())
                flash("Especialidad creada.", "success")
            elif accion == "editar":
                nombre = request.form.get("nombre", "").strip()
                if not nombre:
                    raise ValueError("El nombre es obligatorio.")
                repo.editar_especialidad(
                    int(request.form["id_especialidad"]), nombre, request.form.get("descripcion", "").strip()
                )
                flash("Especialidad actualizada.", "success")
            elif accion == "estado":
                repo.cambiar_estado_especialidad(int(request.form["id_especialidad"]), request.form["nuevo_estado"])
                flash("Estado de la especialidad actualizado.", "success")
            elif accion == "eliminar":
                if repo.eliminar_especialidad(int(request.form["id_especialidad"])):
                    flash("Especialidad eliminada.", "success")
                else:
                    flash("No se puede eliminar: tiene médicos o atenciones asociadas. Usa «Desactivar».", "warning")
        except psycopg2.errors.UniqueViolation:
            flash("Ya existe una especialidad con ese nombre.", "danger")
        except (ValueError, KeyError, psycopg2.Error) as e:
            flash(f"Error: {e}", "danger")
        return redirect(url_for("admin.especialidades"))

    return render_template("admin/especialidades.html", especialidades=repo.listar_especialidades())


# -------------------- H19: CATÁLOGOS --------------------
@admin_bp.route("/catalogos", methods=["GET", "POST"])
@requiere_rol("administrador")
def catalogos():
    if request.method == "POST":
        entidad = request.form.get("entidad")
        accion = request.form.get("accion")
        try:
            if entidad == "aseguradora":
                if accion == "crear":
                    nit = request.form.get("nit", "").strip()
                    razon = request.form.get("razon_social", "").strip()
                    cobertura = _parse_decimal(request.form.get("porcentaje_cobertura"))
                    copago = _parse_decimal(request.form.get("valor_copago"))
                    tels = [t.strip() for t in request.form.get("telefonos", "").split(",") if t.strip()]
                    if not nit or not razon or not tels:
                        raise ValueError("NIT, razón social y al menos un teléfono (mínimo 7 dígitos) son obligatorios.")
                    if cobertura < 0 or cobertura > 100 or copago < 0:
                        raise ValueError("Cobertura debe estar entre 0 y 100 y el copago no puede ser negativo.")
                    repo.crear_aseguradora(nit, razon, cobertura, copago, tels)
                    flash("Aseguradora creada.", "success")
                elif accion == "estado":
                    repo.cambiar_estado_aseguradora(int(request.form["id"]), request.form["nuevo_estado"])
                    flash("Estado de aseguradora actualizado.", "success")
                elif accion == "eliminar":
                    if repo.eliminar_aseguradora(int(request.form["id"])):
                        flash("Aseguradora eliminada.", "success")
                    else:
                        flash("Aseguradora en uso por afiliados: desactívala en lugar de eliminarla.", "warning")

            elif entidad == "medio_pago":
                if accion == "crear":
                    nombre = request.form.get("nombre", "").strip()
                    if not nombre:
                        raise ValueError("El nombre del medio de pago es obligatorio.")
                    repo.crear_medio_pago(nombre, request.form.get("descripcion", "").strip())
                    flash("Medio de pago creado.", "success")
                elif accion == "estado":
                    repo.cambiar_estado_medio_pago(int(request.form["id"]), request.form["nuevo_estado"])
                    flash("Estado del medio de pago actualizado.", "success")
                elif accion == "eliminar":
                    if repo.eliminar_medio_pago(int(request.form["id"])):
                        flash("Medio de pago eliminado.", "success")
                    else:
                        flash("Medio de pago en uso en pagos históricos: solo puede desactivarse.", "warning")

            elif entidad == "estado_atencion":
                if accion == "crear":
                    nombre = request.form.get("nombre", "").strip()
                    if not nombre:
                        raise ValueError("El nombre del estado es obligatorio.")
                    repo.crear_estado_atencion(nombre, request.form.get("descripcion", "").strip())
                    flash("Estado de atención creado.", "success")
                elif accion == "estado":
                    repo.cambiar_estado_atencion_catalogo(int(request.form["id"]), request.form["nuevo_estado"])
                    flash("Vigencia del estado actualizada.", "success")
                elif accion == "eliminar":
                    if repo.eliminar_estado_atencion(int(request.form["id"])):
                        flash("Estado eliminado.", "success")
                    else:
                        flash("Estado en uso por atenciones médicas: solo puede desactivarse.", "warning")

        except psycopg2.errors.UniqueViolation:
            flash("Ya existe un registro con ese identificador/nombre único.", "danger")
        except (ValueError, KeyError, psycopg2.Error) as e:
            flash(f"Error en catálogo: {e}", "danger")
        return redirect(url_for("admin.catalogos"))

    return render_template(
        "admin/catalogos.html",
        aseguradoras=repo.listar_aseguradoras(),
        medios_pago=repo.listar_medios_pago(),
        estados=repo.listar_estados_atencion(),
    )


# -------------------- H20: SERVICIOS ADICIONALES --------------------
@admin_bp.route("/servicios", methods=["GET", "POST"])
@requiere_rol("administrador")
def servicios():
    if request.method == "POST":
        accion = request.form.get("accion")
        try:
            if accion == "crear_categoria":
                nombre = request.form.get("nombre_categoria", "").strip()
                if not nombre:
                    raise ValueError("El nombre de la categoría es obligatorio.")
                repo.crear_categoria_servicio(nombre, request.form.get("descripcion_categoria", "").strip())
                flash("Categoría creada.", "success")

            elif accion in ("crear_servicio", "editar_servicio"):
                nombre = request.form.get("nombre", "").strip()
                tarifa = _parse_decimal(request.form.get("tarifa_actual"))
                id_cat = int(request.form["id_categoria_servicio"])
                if not nombre or tarifa <= 0:
                    raise ValueError("El nombre es obligatorio y la tarifa debe ser mayor que cero.")
                if accion == "crear_servicio":
                    repo.crear_servicio(nombre, request.form.get("descripcion", "").strip(), tarifa, id_cat)
                    flash("Servicio adicional creado.", "success")
                else:
                    repo.editar_servicio(
                        int(request.form["id_servicio"]),
                        nombre,
                        request.form.get("descripcion", "").strip(),
                        tarifa,
                        id_cat,
                    )
                    flash("Servicio actualizado (la nueva tarifa solo aplica a cargos futuros).", "success")

            elif accion == "estado_servicio":
                repo.cambiar_estado_servicio(int(request.form["id_servicio"]), request.form["nuevo_estado"])
                flash("Estado del servicio actualizado.", "success")

            elif accion == "eliminar_servicio":
                if repo.eliminar_servicio(int(request.form["id_servicio"])):
                    flash("Servicio eliminado.", "success")
                else:
                    flash("El servicio tiene cargos registrados: solo se permite desactivarlo.", "warning")

        except psycopg2.errors.UniqueViolation:
            flash("Ya existe un registro con ese nombre.", "danger")
        except (ValueError, KeyError, psycopg2.Error) as e:
            flash(f"Error: {e}", "danger")
        return redirect(url_for("admin.servicios"))

    return render_template(
        "admin/servicios.html",
        categorias=repo.listar_categorias_servicio(),
        servicios=repo.listar_servicios_adicionales(),
    )
