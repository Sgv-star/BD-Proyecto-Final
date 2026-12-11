from app.db import get_cursor


# -------------------- H27: OCUPACIÓN DE MÉDICOS --------------------
def listar_especialidades_filtro():
    with get_cursor() as cur:
        cur.execute("SELECT id_especialidad, nombre FROM especialidad ORDER BY nombre;")
        return cur.fetchall()


def reporte_ocupacion_medicos(fecha_inicio, fecha_fin, id_especialidad=None):
    sql = """
        WITH dias_periodo AS (
            SELECT
                d::DATE AS fecha,
                (ARRAY['lunes','martes','miercoles','jueves','viernes','sabado','domingo'])
                    [EXTRACT(ISODOW FROM d)::INT] AS dia_semana
            FROM generate_series(%s::DATE, %s::DATE, INTERVAL '1 day') AS d
        ),
        horas_programadas AS (
            SELECT
                hm.id_medico,
                ROUND(COALESCE(SUM(EXTRACT(EPOCH FROM (hm.hora_fin - hm.hora_inicio)) / 3600.0), 0), 2) AS horas_bloque_periodo
            FROM horario_medico hm
            JOIN dias_periodo dp ON dp.dia_semana = hm.dia_semana
            WHERE hm.estado = 'activo'
            GROUP BY hm.id_medico
        ),
        horas_atendidas AS (
            SELECT
                am.id_medico,
                COUNT(*) AS total_atenciones,
                ROUND(COALESCE(SUM(EXTRACT(EPOCH FROM (am.hora_fin - am.hora_inicio)) / 3600.0), 0), 2) AS horas_atencion
            FROM atencion_medica am
            JOIN estado_atencion ea ON ea.id_estado = am.id_estado
            WHERE am.fecha_atencion BETWEEN %s::DATE AND %s::DATE
              AND am.hora_fin IS NOT NULL
              AND LOWER(ea.nombre) = 'finalizada'
            GROUP BY am.id_medico
        )
        SELECT
            m.id_personal AS id_medico,
            CONCAT_WS(' ', p.primer_nombre, p.primer_apellido) AS nombre_medico,
            m.registro_medico,
            m.consultorio,
            STRING_AGG(DISTINCT esp.nombre, ', ' ORDER BY esp.nombre) AS especialidades,
            COALESCE(hp.horas_bloque_periodo, 0) AS horas_programadas,
            COALESCE(ha.horas_atencion, 0) AS horas_atendidas,
            COALESCE(ha.total_atenciones, 0) AS total_atenciones,
            CASE
                WHEN COALESCE(hp.horas_bloque_periodo, 0) = 0 THEN 'sin horario'
                ELSE CONCAT(ROUND((COALESCE(ha.horas_atencion, 0) / hp.horas_bloque_periodo) * 100.0, 2), '%%')
            END AS ocupacion_texto,
            CASE
                WHEN COALESCE(hp.horas_bloque_periodo, 0) = 0 THEN NULL
                ELSE ROUND((COALESCE(ha.horas_atencion, 0) / hp.horas_bloque_periodo) * 100.0, 2)
            END AS ocupacion_pct
        FROM medico m
        JOIN personal p ON p.id_personal = m.id_personal
        LEFT JOIN medico_especialidad me ON me.id_medico = m.id_personal
        LEFT JOIN especialidad esp ON esp.id_especialidad = me.id_especialidad
        LEFT JOIN horas_programadas hp ON hp.id_medico = m.id_personal
        LEFT JOIN horas_atendidas ha ON ha.id_medico = m.id_personal
        WHERE p.estado_laboral = 'activo'
          AND (%s IS NULL OR EXISTS (
                SELECT 1 FROM medico_especialidad me2
                WHERE me2.id_medico = m.id_personal AND me2.id_especialidad = %s
          ))
        GROUP BY m.id_personal, p.primer_nombre, p.primer_apellido,
                 m.registro_medico, m.consultorio,
                 hp.horas_bloque_periodo, ha.horas_atencion, ha.total_atenciones
        ORDER BY ocupacion_pct DESC NULLS LAST, nombre_medico;
    """
    params = (fecha_inicio, fecha_fin, fecha_inicio, fecha_fin, id_especialidad, id_especialidad)
    with get_cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


# -------------------- H29: TASA DE CANCELACIÓN DE CITAS --------------------
AGRUPACIONES_PERMITIDAS = {
    "general": {
        "select": "'Todas las citas' AS grupo",
        "group_by": "",
    },
    "medico": {
        "select": "CONCAT_WS(' ', pm.primer_nombre, pm.primer_apellido) AS grupo",
        "group_by": "GROUP BY pm.id_personal, pm.primer_nombre, pm.primer_apellido",
    },
    "especialidad": {
        "select": "COALESCE(esp.nombre, 'Sin especialidad') AS grupo",
        "group_by": "GROUP BY esp.nombre",
    },
    "tipo_consulta": {
        "select": "tc.nombre AS grupo",
        "group_by": "GROUP BY tc.nombre",
    },
}


def reporte_tasa_cancelacion(fecha_inicio, fecha_fin, agrupar_por="general"):
    config = AGRUPACIONES_PERMITIDAS.get(agrupar_por, AGRUPACIONES_PERMITIDAS["general"])

    sql_tasa = f"""
        SELECT
            {config['select']},
            COUNT(*) AS citas_agendadas,
            COUNT(*) FILTER (WHERE LOWER(ea.nombre) = 'cancelada') AS citas_canceladas,
            ROUND(
                (COUNT(*) FILTER (WHERE LOWER(ea.nombre) = 'cancelada')::NUMERIC
                 / NULLIF(COUNT(*), 0)) * 100.0,
                2
            ) AS tasa_cancelacion_pct
        FROM cita c
        JOIN atencion_medica am ON am.id_atencion = c.id_atencion
        JOIN estado_atencion ea ON ea.id_estado = am.id_estado
        JOIN personal pm ON pm.id_personal = am.id_medico
        JOIN tipo_consulta tc ON tc.id_consulta = am.id_consulta
        LEFT JOIN especialidad esp ON esp.id_especialidad = am.id_especialidad
        WHERE am.fecha_atencion BETWEEN %s::DATE AND %s::DATE
        {config['group_by']}
        ORDER BY tasa_cancelacion_pct DESC NULLS LAST;
    """

    sql_motivos = """
        SELECT
            COALESCE(NULLIF(TRIM(am.motivo_cancelacion), ''), 'Sin motivo registrado') AS motivo,
            COUNT(*) AS cantidad
        FROM cita c
        JOIN atencion_medica am ON am.id_atencion = c.id_atencion
        JOIN estado_atencion ea ON ea.id_estado = am.id_estado
        WHERE am.fecha_atencion BETWEEN %s::DATE AND %s::DATE
          AND LOWER(ea.nombre) = 'cancelada'
        GROUP BY motivo
        ORDER BY cantidad DESC, motivo;
    """

    with get_cursor() as cur:
        cur.execute(sql_tasa, (fecha_inicio, fecha_fin))
        tasas = cur.fetchall()
        cur.execute(sql_motivos, (fecha_inicio, fecha_fin))
        motivos = cur.fetchall()

    return tasas, motivos
