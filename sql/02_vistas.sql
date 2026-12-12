-- ============================================================================
-- VISTAS DE ATRIBUTOS DERIVADOS Y SOPORTE A REPORTES
-- ============================================================================

-- 1. Personal con nombre completo y antigüedad en años (derivado)
CREATE OR REPLACE VIEW vw_personal_detalle AS
SELECT
    p.id_personal,
    p.tipo_documento,
    p.numero_documento,
    CONCAT_WS(' ', p.primer_nombre, p.segundo_nombre, p.primer_apellido, p.segundo_apellido) AS nombre_completo,
    p.correo,
    p.fecha_ingreso,
    EXTRACT(YEAR FROM AGE(CURRENT_DATE, p.fecha_ingreso))::INTEGER AS antiguedad_anios,
    p.estado_laboral,
    p.id_supervisor,
    CASE
        WHEN a.id_personal IS NOT NULL THEN 'administrativo'
        WHEN m.id_personal IS NOT NULL THEN 'medico'
        ELSE 'sin_subtipo'
    END AS tipo_personal,
    a.cargo,
    a.nivel_acceso,
    m.registro_medico,
    m.consultorio
FROM personal p
LEFT JOIN administrativo a ON a.id_personal = p.id_personal
LEFT JOIN medico m ON m.id_personal = p.id_personal;

-- 2. Pacientes con nombre completo, edad (derivado) y categoría
CREATE OR REPLACE VIEW vw_paciente_detalle AS
SELECT
    pa.id_paciente,
    pa.tipo_documento,
    pa.numero_documento,
    CONCAT_WS(' ', pa.primer_nombre, pa.segundo_nombre, pa.primer_apellido, pa.segundo_apellido) AS nombre_completo,
    pa.nacimiento,
    EXTRACT(YEAR FROM AGE(CURRENT_DATE, pa.nacimiento))::INTEGER AS edad,
    pa.sexo,
    pa.correo,
    CONCAT_WS(', ', pa.via, pa.barrio, pa.municipio) AS direccion_completa,
    pa.fecha_registro,
    pa.id_codeudor,
    CASE
        WHEN af.id_paciente IS NOT NULL THEN 'afiliado'
        WHEN pc.id_paciente IS NOT NULL THEN 'convenio'
        WHEN pt.id_paciente IS NOT NULL THEN 'particular'
        ELSE 'sin_categoria'
    END AS categoria
FROM paciente pa
LEFT JOIN afiliado af ON af.id_paciente = pa.id_paciente
LEFT JOIN paciente_convenio pc ON pc.id_paciente = pa.id_paciente
LEFT JOIN particular pt ON pt.id_paciente = pa.id_paciente;

-- 3. Convenios con atributo derivado «vigente» (H17 y H3)
CREATE OR REPLACE VIEW vw_convenio_vigente AS
SELECT
    c.id_convenio,
    c.nit_empresa,
    e.razon_social_empresa,
    c.porcentaje_descuento,
    c.beneficios,
    c.fecha_inicio,
    c.fecha_fin,
    c.estado,
    (c.estado = 'activo' AND CURRENT_DATE BETWEEN c.fecha_inicio AND c.fecha_fin) AS vigente,
    c.id_administrativo,
    CONCAT_WS(' ', p.primer_nombre, p.primer_apellido) AS gestionado_por
FROM convenio c
JOIN empresa_convenio e ON e.nit_empresa = c.nit_empresa
JOIN personal p ON p.id_personal = c.id_administrativo;

-- 4. Horarios de médicos con atributo derivado «horas_bloque» (H27)
CREATE OR REPLACE VIEW vw_horario_medico AS
SELECT
    hm.id_horario,
    hm.id_medico,
    CONCAT_WS(' ', p.primer_nombre, p.primer_apellido) AS nombre_medico,
    m.consultorio,
    hm.nro_bloque,
    hm.dia_semana,
    hm.hora_inicio,
    hm.hora_fin,
    ROUND(EXTRACT(EPOCH FROM (hm.hora_fin - hm.hora_inicio)) / 3600.0, 2) AS horas_bloque,
    hm.estado
FROM horario_medico hm
JOIN medico m ON m.id_personal = hm.id_medico
JOIN personal p ON p.id_personal = m.id_personal;

-- 5. Atenciones médicas con atributo derivado «duracion_minutos» (H27 y H29)
CREATE OR REPLACE VIEW vw_atencion_detalle AS
SELECT
    am.id_atencion,
    am.fecha_atencion,
    am.hora_inicio,
    am.hora_fin,
    CASE
        WHEN am.hora_fin IS NOT NULL
        THEN ROUND(EXTRACT(EPOCH FROM (am.hora_fin - am.hora_inicio)) / 60.0, 2)
        ELSE NULL
    END AS duracion_minutos,
    am.motivo_consulta,
    am.motivo_cancelacion,
    am.id_paciente,
    am.id_medico,
    CONCAT_WS(' ', pm.primer_nombre, pm.primer_apellido) AS nombre_medico,
    am.id_consulta,
    tc.nombre AS tipo_consulta,
    am.id_especialidad,
    esp.nombre AS especialidad,
    am.id_estado,
    ea.nombre AS estado_atencion,
    CASE
        WHEN ci.id_atencion IS NOT NULL THEN 'cita'
        WHEN tu.id_atencion IS NOT NULL THEN 'turno'
        ELSE 'sin_subtipo'
    END AS tipo_atencion,
    ci.canal_agendamiento,
    tu.numero_turno,
    tu.prioridad
FROM atencion_medica am
JOIN personal pm ON pm.id_personal = am.id_medico
JOIN tipo_consulta tc ON tc.id_consulta = am.id_consulta
LEFT JOIN especialidad esp ON esp.id_especialidad = am.id_especialidad
JOIN estado_atencion ea ON ea.id_estado = am.id_estado
LEFT JOIN cita ci ON ci.id_atencion = am.id_atencion
LEFT JOIN turno tu ON tu.id_atencion = am.id_atencion;

-- 6. Cargos de servicio y facturas con valor_total derivado (3FN)
CREATE OR REPLACE VIEW vw_cargo_servicio_detalle AS
SELECT
    cs.numero_cargo,
    cs.fecha_cargo,
    cs.hora_cargo,
    cs.cantidad,
    cs.valor_unitario,
    (cs.cantidad * cs.valor_unitario) AS valor_total,
    cs.id_atencion,
    cs.id_servicio,
    sa.nombre AS nombre_servicio,
    cat.nombre AS categoria_servicio
FROM cargo_servicio cs
JOIN servicio_adicional sa ON sa.id_servicio = cs.id_servicio
JOIN categoria_servicio cat ON cat.id_categoria_servicio = sa.id_categoria_servicio;

CREATE OR REPLACE VIEW vw_factura_detalle AS
SELECT
    f.numero_factura,
    f.fecha_emision,
    f.hora_emision,
    f.valor_consulta,
    f.valor_descuento,
    f.total_servicios,
    (f.valor_consulta - f.valor_descuento + f.total_servicios) AS valor_total,
    f.estado_pago,
    f.id_atencion
FROM factura f;

-- 7. Agenda del día: citas y turnos con los datos del paciente ya unidos
CREATE OR REPLACE VIEW vw_agenda_del_dia AS
SELECT
    ad.id_atencion,
    ad.fecha_atencion,
    ad.hora_inicio,
    ad.hora_fin,
    ad.id_paciente,
    pd.nombre_completo AS nombre_paciente,
    pd.numero_documento,
    ad.id_medico,
    ad.nombre_medico,
    ad.tipo_consulta,
    ad.especialidad,
    ad.estado_atencion,
    ad.tipo_atencion,
    ad.canal_agendamiento,
    ad.numero_turno,
    ad.prioridad,
    ad.motivo_consulta
FROM vw_atencion_detalle ad
JOIN vw_paciente_detalle pd ON pd.id_paciente = ad.id_paciente;
