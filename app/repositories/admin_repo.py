from app.db import get_cursor

# ---------------- H16: TARIFAS DE CONSULTA ----------------
def listar_tipos_consulta():
    sql = """
        SELECT tc.id_consulta, tc.nombre, tc.descripcion, tc.costo_actual, tc.estado,
               (SELECT CONCAT_WS(' ', p.primer_nombre, p.primer_apellido)
                FROM fija_tarifa ft
                JOIN personal p ON p.id_personal = ft.id_administrativo
                WHERE ft.id_consulta = tc.id_consulta
                ORDER BY ft.fecha_fijacion DESC LIMIT 1) AS ultimo_admin,
               (SELECT ft.fecha_fijacion
                FROM fija_tarifa ft
                WHERE ft.id_consulta = tc.id_consulta
                ORDER BY ft.fecha_fijacion DESC LIMIT 1) AS fecha_ultimo_cambio
        FROM tipo_consulta tc
        ORDER BY tc.id_consulta;
    """
    with get_cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()


def actualizar_tarifa_consulta(id_consulta, nuevo_costo, id_administrativo):
    with get_cursor(commit=True) as cur:
        cur.execute(
            "UPDATE tipo_consulta SET costo_actual = %s WHERE id_consulta = %s;",
            (nuevo_costo, id_consulta),
        )
        cur.execute(
            """
            INSERT INTO fija_tarifa (id_administrativo, id_consulta, tarifa_fija)
            VALUES (%s, %s, %s);
            """,
            (id_administrativo, id_consulta, nuevo_costo),
        )


def historial_tarifas():
    sql = """
        SELECT ft.fecha_fijacion, tc.nombre AS tipo_consulta, ft.tarifa_fija,
               CONCAT_WS(' ', p.primer_nombre, p.primer_apellido) AS administrador
        FROM fija_tarifa ft
        JOIN tipo_consulta tc ON tc.id_consulta = ft.id_consulta
        JOIN personal p ON p.id_personal = ft.id_administrativo
        ORDER BY ft.fecha_fijacion DESC
        LIMIT 20;
    """
    with get_cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()


# ---------------- H17: CONVENIOS EMPRESARIALES ----------------
def listar_convenios():
    with get_cursor() as cur:
        cur.execute("SELECT * FROM vw_convenio_vigente ORDER BY id_convenio DESC;")
        return cur.fetchall()


def crear_convenio(nit, razon_social, descuento, beneficios, fecha_inicio, fecha_fin, id_admin):
    with get_cursor(commit=True) as cur:
        cur.execute(
            """
            INSERT INTO empresa_convenio (nit_empresa, razon_social_empresa)
            VALUES (%s, %s)
            ON CONFLICT (nit_empresa) DO UPDATE
            SET razon_social_empresa = EXCLUDED.razon_social_empresa;
            """,
            (nit, razon_social),
        )
        cur.execute(
            """
            INSERT INTO convenio (nit_empresa, porcentaje_descuento, beneficios,
                                  fecha_inicio, fecha_fin, estado, id_administrativo)
            VALUES (%s, %s, %s, %s, %s, 'activo', %s);
            """,
            (nit, descuento, beneficios, fecha_inicio, fecha_fin, id_admin),
        )


def editar_convenio(id_convenio, descuento, beneficios, fecha_inicio, fecha_fin, id_admin):
    with get_cursor(commit=True) as cur:
        cur.execute(
            """
            UPDATE convenio
            SET porcentaje_descuento = %s, beneficios = %s,
                fecha_inicio = %s, fecha_fin = %s, id_administrativo = %s
            WHERE id_convenio = %s;
            """,
            (descuento, beneficios, fecha_inicio, fecha_fin, id_admin, id_convenio),
        )


def eliminar_o_desactivar_convenio(id_convenio, forzar_desactivar=False):
    with get_cursor(commit=True) as cur:
        cur.execute("SELECT COUNT(*) AS total FROM paciente_convenio WHERE id_convenio = %s;", (id_convenio,))
        en_uso = cur.fetchone()["total"] > 0
        if en_uso or forzar_desactivar:
            cur.execute("UPDATE convenio SET estado = 'inactivo' WHERE id_convenio = %s;", (id_convenio,))
            return "desactivado", en_uso
        cur.execute("DELETE FROM convenio WHERE id_convenio = %s;", (id_convenio,))
        return "eliminado", False


def cambiar_estado_convenio(id_convenio, estado):
    with get_cursor(commit=True) as cur:
        cur.execute("UPDATE convenio SET estado = %s WHERE id_convenio = %s;", (estado, id_convenio))


# ---------------- H18: ESPECIALIDADES ----------------
def listar_especialidades():
    sql = """
        SELECT e.id_especialidad, e.nombre, e.descripcion, e.estado,
               COUNT(DISTINCT me.id_medico) AS total_medicos
        FROM especialidad e
        LEFT JOIN medico_especialidad me ON me.id_especialidad = e.id_especialidad
        GROUP BY e.id_especialidad
        ORDER BY e.nombre;
    """
    with get_cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()


def crear_especialidad(nombre, descripcion):
    with get_cursor(commit=True) as cur:
        cur.execute(
            "INSERT INTO especialidad (nombre, descripcion, estado) VALUES (%s, %s, 'activo');",
            (nombre, descripcion or None),
        )


def editar_especialidad(id_especialidad, nombre, descripcion):
    with get_cursor(commit=True) as cur:
        cur.execute(
            "UPDATE especialidad SET nombre = %s, descripcion = %s WHERE id_especialidad = %s;",
            (nombre, descripcion or None, id_especialidad),
        )


def cambiar_estado_especialidad(id_especialidad, estado):
    with get_cursor(commit=True) as cur:
        cur.execute("UPDATE especialidad SET estado = %s WHERE id_especialidad = %s;", (estado, id_especialidad))


def eliminar_especialidad(id_especialidad):
    with get_cursor(commit=True) as cur:
        cur.execute(
            """
            SELECT (SELECT COUNT(*) FROM medico_especialidad WHERE id_especialidad = %s) +
                   (SELECT COUNT(*) FROM atencion_medica WHERE id_especialidad = %s) AS uso;
            """,
            (id_especialidad, id_especialidad),
        )
        if cur.fetchone()["uso"] > 0:
            return False
        cur.execute("DELETE FROM especialidad WHERE id_especialidad = %s;", (id_especialidad,))
        return True


# ---------------- H19: CATÁLOGOS (ASEGURADORAS, MEDIOS DE PAGO, ESTADOS) ----------------
def listar_aseguradoras():
    sql = """
        SELECT a.*,
               COALESCE(STRING_AGG(t.telefono_contacto, ', '), '') AS telefonos,
               (SELECT COUNT(*) FROM afiliado af WHERE af.id_aseguradora = a.id_aseguradora) AS en_uso
        FROM aseguradora a
        LEFT JOIN aseguradora_telefono t ON t.id_aseguradora = a.id_aseguradora
        GROUP BY a.id_aseguradora
        ORDER BY a.razon_social;
    """
    with get_cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()


def crear_aseguradora(nit, razon_social, cobertura, copago, telefonos):
    with get_cursor(commit=True) as cur:
        cur.execute(
            """
            INSERT INTO aseguradora (nit, razon_social, porcentaje_cobertura, valor_copago, estado)
            VALUES (%s, %s, %s, %s, 'activo')
            RETURNING id_aseguradora;
            """,
            (nit, razon_social, cobertura, copago),
        )
        id_as = cur.fetchone()["id_aseguradora"]
        for tel in telefonos:
            cur.execute(
                "INSERT INTO aseguradora_telefono (id_aseguradora, telefono_contacto) VALUES (%s, %s);",
                (id_as, tel),
            )


def cambiar_estado_aseguradora(id_aseguradora, estado):
    with get_cursor(commit=True) as cur:
        cur.execute("UPDATE aseguradora SET estado = %s WHERE id_aseguradora = %s;", (estado, id_aseguradora))


def eliminar_aseguradora(id_aseguradora):
    with get_cursor(commit=True) as cur:
        cur.execute("SELECT COUNT(*) AS uso FROM afiliado WHERE id_aseguradora = %s;", (id_aseguradora,))
        if cur.fetchone()["uso"] > 0:
            return False
        cur.execute("DELETE FROM aseguradora WHERE id_aseguradora = %s;", (id_aseguradora,))
        return True


def listar_medios_pago():
    sql = """
        SELECT mp.*, (SELECT COUNT(*) FROM pago p WHERE p.id_medio_pago = mp.id_medio_pago) AS en_uso
        FROM medio_pago mp ORDER BY mp.nombre;
    """
    with get_cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()


def crear_medio_pago(nombre, descripcion):
    with get_cursor(commit=True) as cur:
        cur.execute(
            "INSERT INTO medio_pago (nombre, descripcion, estado) VALUES (%s, %s, 'activo');",
            (nombre, descripcion or None),
        )


def cambiar_estado_medio_pago(id_medio_pago, estado):
    with get_cursor(commit=True) as cur:
        cur.execute("UPDATE medio_pago SET estado = %s WHERE id_medio_pago = %s;", (estado, id_medio_pago))


def eliminar_medio_pago(id_medio_pago):
    with get_cursor(commit=True) as cur:
        cur.execute("SELECT COUNT(*) AS uso FROM pago WHERE id_medio_pago = %s;", (id_medio_pago,))
        if cur.fetchone()["uso"] > 0:
            return False
        cur.execute("DELETE FROM medio_pago WHERE id_medio_pago = %s;", (id_medio_pago,))
        return True


def listar_estados_atencion():
    sql = """
        SELECT ea.*, (SELECT COUNT(*) FROM atencion_medica am WHERE am.id_estado = ea.id_estado) AS en_uso
        FROM estado_atencion ea ORDER BY ea.id_estado;
    """
    with get_cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()


def crear_estado_atencion(nombre, descripcion):
    with get_cursor(commit=True) as cur:
        cur.execute(
            "INSERT INTO estado_atencion (nombre, descripcion, estado) VALUES (%s, %s, 'activo');",
            (nombre.lower(), descripcion or None),
        )


def cambiar_estado_atencion_catalogo(id_estado, estado):
    with get_cursor(commit=True) as cur:
        cur.execute("UPDATE estado_atencion SET estado = %s WHERE id_estado = %s;", (estado, id_estado))


def eliminar_estado_atencion(id_estado):
    with get_cursor(commit=True) as cur:
        cur.execute("SELECT COUNT(*) AS uso FROM atencion_medica WHERE id_estado = %s;", (id_estado,))
        if cur.fetchone()["uso"] > 0:
            return False
        cur.execute("DELETE FROM estado_atencion WHERE id_estado = %s;", (id_estado,))
        return True


# ---------------- H20: SERVICIOS ADICIONALES Y CATEGORÍAS ----------------
def listar_categorias_servicio():
    with get_cursor() as cur:
        cur.execute("SELECT * FROM categoria_servicio ORDER BY nombre;")
        return cur.fetchall()


def crear_categoria_servicio(nombre, descripcion):
    with get_cursor(commit=True) as cur:
        cur.execute(
            "INSERT INTO categoria_servicio (nombre, descripcion, estado) VALUES (%s, %s, 'activo');",
            (nombre, descripcion or None),
        )


def listar_servicios_adicionales():
    sql = """
        SELECT sa.*, cs.nombre AS categoria_nombre,
               (SELECT COUNT(*) FROM cargo_servicio cg WHERE cg.id_servicio = sa.id_servicio) AS total_cargos
        FROM servicio_adicional sa
        JOIN categoria_servicio cs ON cs.id_categoria_servicio = sa.id_categoria_servicio
        ORDER BY cs.nombre, sa.nombre;
    """
    with get_cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()


def crear_servicio(nombre, descripcion, tarifa, id_categoria):
    with get_cursor(commit=True) as cur:
        cur.execute(
            """
            INSERT INTO servicio_adicional (nombre, descripcion, tarifa_actual, estado, id_categoria_servicio)
            VALUES (%s, %s, %s, 'activo', %s);
            """,
            (nombre, descripcion or None, tarifa, id_categoria),
        )


def editar_servicio(id_servicio, nombre, descripcion, tarifa, id_categoria):
    # Solo actualiza tarifa_actual; los cargos pasados en cargo_servicio conservan su valor_unitario
    with get_cursor(commit=True) as cur:
        cur.execute(
            """
            UPDATE servicio_adicional
            SET nombre = %s, descripcion = %s, tarifa_actual = %s, id_categoria_servicio = %s
            WHERE id_servicio = %s;
            """,
            (nombre, descripcion or None, tarifa, id_categoria, id_servicio),
        )


def cambiar_estado_servicio(id_servicio, estado):
    with get_cursor(commit=True) as cur:
        cur.execute("UPDATE servicio_adicional SET estado = %s WHERE id_servicio = %s;", (estado, id_servicio))


def eliminar_servicio(id_servicio):
    with get_cursor(commit=True) as cur:
        cur.execute("SELECT COUNT(*) AS uso FROM cargo_servicio WHERE id_servicio = %s;", (id_servicio,))
        if cur.fetchone()["uso"] > 0:
            return False
        cur.execute("DELETE FROM servicio_adicional WHERE id_servicio = %s;", (id_servicio,))
        return True
