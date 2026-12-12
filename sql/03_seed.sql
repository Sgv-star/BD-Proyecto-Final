-- ============================================================================
-- DATOS DE PRUEBA (SEED) - CENTRO MÉDICO «SALUD VITAL»
-- ============================================================================

-- 1. PERSONAL (1: Directora, 2: Administrador, 3: Recepcionista, 4-7: Médicos)
INSERT INTO personal (tipo_documento, numero_documento, primer_nombre, segundo_nombre, primer_apellido, segundo_apellido, correo, fecha_ingreso, estado_laboral, id_supervisor)
VALUES
    ('CC', '10010001', 'Laura',   'María',   'Gómez',     'Salazar',  'direccion@saludvital.co',   DATE '2020-01-15', 'activo', NULL),
    ('CC', '10010002', 'Carlos',  'Andrés',  'Mendoza',   'Ríos',     'admin@saludvital.co',       DATE '2021-03-10', 'activo', 1),
    ('CC', '10010003', 'Sofía',   NULL,      'Ramírez',   'López',    'recepcion@saludvital.co',   DATE '2022-06-01', 'activo', 2),
    ('CC', '20010001', 'Andrés',  'Felipe',  'Castro',    'Díaz',     'acastro@saludvital.co',     DATE '2021-08-20', 'activo', 1),
    ('CC', '20010002', 'Valentina', NULL,    'Herrera',   'Pardo',    'vherrera@saludvital.co',    DATE '2022-02-14', 'activo', 1),
    ('CC', '20010003', 'Diego',   'Alejandro','Morales',  'Vega',     'dmorales@saludvital.co',    DATE '2023-05-02', 'activo', 1),
    ('CE', '20010004', 'Camila',  'Andrea',  'Suárez',    'Mejía',    'csuarez@saludvital.co',     DATE '2024-01-10', 'activo', 1);

INSERT INTO personal_telefono (id_personal, telefono) VALUES
    (1, '3105550001'), (2, '3105550002'), (3, '3105550003'),
    (4, '3115550004'), (5, '3115550005'), (6, '3115550006'), (7, '3115550007');

INSERT INTO administrativo (id_personal, cargo, nivel_acceso) VALUES
    (1, 'Directora General',       'direccion'),
    (2, 'Jefe Administrativo',     'administrador'),
    (3, 'Auxiliar de Recepción',   'recepcionista');

INSERT INTO medico (id_personal, registro_medico, consultorio) VALUES
    (4, 'RM-88401', 'C-101'),
    (5, 'RM-88402', 'C-102'),
    (6, 'RM-88403', 'C-201'),
    (7, 'RM-88404', 'C-202'); -- Médico sin bloques de horario para validar H27

-- Usuarios base (los hashes reales de Werkzeug los actualiza scripts/init_db.py)
INSERT INTO usuario_sistema (username, password_hash, estado, id_personal) VALUES
    ('direccion', 'PENDIENTE_INIT', 'activo', 1),
    ('admin',     'PENDIENTE_INIT', 'activo', 2),
    ('recepcion', 'PENDIENTE_INIT', 'activo', 3);

-- 2. ESPECIALIDADES Y MÉDICO-ESPECIALIDAD
INSERT INTO especialidad (nombre, descripcion, estado) VALUES
    ('Medicina General', 'Atención primaria integral', 'activo'),
    ('Cardiología',      'Diagnóstico y tratamiento cardiovascular', 'activo'),
    ('Pediatría',        'Atención médica infantil y adolescente', 'activo'),
    ('Odontología',      'Salud oral preventiva y correctiva', 'activo'),
    ('Dermatología',     'Cuidado de la piel (sin médicos asignados aún)', 'activo');

INSERT INTO medico_especialidad (id_medico, id_especialidad) VALUES
    (4, 1), (4, 2),
    (5, 3),
    (6, 4),
    (7, 1);

-- 3. HORARIOS MÉDICOS (Médico 7 queda sin bloques a propósito para H27)
INSERT INTO horario_medico (id_medico, nro_bloque, dia_semana, hora_inicio, hora_fin, estado) VALUES
    (4, 1, 'lunes',     TIME '08:00', TIME '12:00', 'activo'),
    (4, 2, 'miercoles', TIME '08:00', TIME '12:00', 'activo'),
    (4, 3, 'viernes',   TIME '14:00', TIME '18:00', 'activo'),
    (5, 1, 'martes',    TIME '08:00', TIME '12:00', 'activo'),
    (5, 2, 'jueves',    TIME '08:00', TIME '12:00', 'activo'),
    (6, 1, 'lunes',     TIME '14:00', TIME '18:00', 'activo'),
    (6, 2, 'jueves',    TIME '14:00', TIME '18:00', 'activo');

-- 4. TIPOS DE CONSULTA Y TRAZABILIDAD DE TARIFAS (H16)
INSERT INTO tipo_consulta (nombre, descripcion, costo_actual, estado) VALUES
    ('General',       'Consulta de medicina general', 55000.00, 'activo'),
    ('Especializada', 'Consulta con especialista',    120000.00, 'activo'),
    ('Odontológica',  'Valoración odontológica',      75000.00, 'activo'),
    ('Urgencias',     'Atención prioritaria inmediata', 95000.00, 'activo');

INSERT INTO fija_tarifa (id_administrativo, id_consulta, tarifa_fija) VALUES
    (2, 1, 55000.00), (2, 2, 120000.00), (2, 3, 75000.00), (2, 4, 95000.00);

-- 5. EMPRESAS Y CONVENIOS (1 vigente, 1 vencido para validar H17)
INSERT INTO empresa_convenio (nit_empresa, razon_social_empresa) VALUES
    ('900111222-1', 'Tecnología del Valle S.A.S.'),
    ('900333444-2', 'Industrias Pacífico S.A.');

INSERT INTO convenio (nit_empresa, porcentaje_descuento, beneficios, fecha_inicio, fecha_fin, estado, id_administrativo) VALUES
    ('900111222-1', 20.00, '20% en consultas y prioridad en laboratorio', CURRENT_DATE - 90,  CURRENT_DATE + 180, 'activo', 2),
    ('900333444-2', 15.00, '15% en consultas generales (convenio vencido)', CURRENT_DATE - 365, CURRENT_DATE - 30,  'activo', 2);

-- 6. ASEGURADORAS Y TELÉFONOS (H19)
INSERT INTO aseguradora (nit, razon_social, porcentaje_cobertura, valor_copago, estado) VALUES
    ('800100200-1', 'EPS Salud Integral', 80.00, 15000.00, 'activo'),
    ('800300400-2', 'Nueva Cobertura Médica', 70.00, 22000.00, 'activo');

INSERT INTO aseguradora_telefono (id_aseguradora, telefono_contacto) VALUES
    (1, '6025551000'), (1, '018000911000'), (2, '6025552000');

-- 7. ESTADOS DE ATENCIÓN Y MEDIOS DE PAGO (H19)
INSERT INTO estado_atencion (nombre, descripcion, estado) VALUES
    ('programada', 'Cita agendada pendiente de asistencia', 'activo'),
    ('en espera',  'Paciente en sala de espera con turno',  'activo'),
    ('en curso',   'Atención médica en desarrollo',         'activo'),
    ('finalizada', 'Consulta culminada satisfactoriamente', 'activo'),
    ('cancelada',  'Cita cancelada antes de ser atendida',  'activo');

INSERT INTO medio_pago (nombre, descripcion, estado) VALUES
    ('Efectivo',            'Pago en caja en efectivo', 'activo'),
    ('Tarjeta Débito',      'Datáfono débito',          'activo'),
    ('Tarjeta Crédito',     'Datáfono crédito',         'activo'),
    ('Transferencia PSE',   'Transferencia bancaria',   'activo');

-- 8. CATEGORÍAS Y SERVICIOS ADICIONALES (H20)
INSERT INTO categoria_servicio (nombre, descripcion, estado) VALUES
    ('Laboratorio',  'Exámenes clínicos y de sangre',  'activo'),
    ('Rayos X',      'Imágenes diagnósticas',          'activo'),
    ('Fisioterapia', 'Sesiones de rehabilitación',     'activo'),
    ('Vacunación',   'Inmunización y biológicos',      'activo');

INSERT INTO servicio_adicional (nombre, descripcion, tarifa_actual, estado, id_categoria_servicio) VALUES
    ('Cuadro Hemático',        'Hemograma completo',            38000.00, 'activo', 1),
    ('Perfil Lipídico',        'Colesterol y triglicéridos',    45000.00, 'activo', 1),
    ('Radiografía de Tórax',   'Placa digital PA y lateral',    85000.00, 'activo', 2),
    ('Sesión de Fisioterapia', 'Terapia física 45 minutos',     60000.00, 'activo', 3),
    ('Vacuna Influenza',       'Dosis anual tetravalente',      52000.00, 'activo', 4);

-- 9. PACIENTES (afiliado, particular, convenio + codeudor)
INSERT INTO paciente (tipo_documento, numero_documento, primer_nombre, segundo_nombre, primer_apellido, segundo_apellido, nacimiento, sexo, correo, via, barrio, municipio, fecha_registro, id_codeudor)
VALUES
    ('CC', '30010001', 'Juan',    'Pablo',  'Ospina',  'Rojas',  DATE '1992-04-12', 'M', 'jospina@correo.co',  'Cra 45 #12-30', 'Ingenio',     'Cali', CURRENT_DATE - 60, NULL),
    ('CC', '30010002', 'Mariana', NULL,     'Torres',  'Cruz',   DATE '1988-09-23', 'F', 'mtorres@correo.co',  'Cll 9 #20-15',  'San Fernando','Cali', CURRENT_DATE - 50, 1),
    ('CC', '30010003', 'Esteban', 'José',   'Quintero','Mina',   DATE '1995-11-05', 'M', 'equintero@correo.co','Av 6N #18-40',  'Granada',     'Cali', CURRENT_DATE - 40, NULL),
    ('TI', '30010004', 'Lucía',   NULL,     'Giraldo', 'Pérez',  DATE '2014-03-19', 'F', 'lgiraldo@correo.co', 'Cll 14 #65-10', 'Limonar',     'Cali', CURRENT_DATE - 30, 1);

INSERT INTO paciente_telefono (id_paciente, telefono) VALUES
    (1, '3154000001'), (1, '6024000001'), (2, '3154000002'), (3, '3154000003'), (4, '3154000004');

INSERT INTO afiliado (id_paciente, numero_afiliacion, tipo_afiliacion, regimen, fecha_afiliacion, id_aseguradora) VALUES
    (1, 'AF-9001', 'cotizante',    'contributivo', DATE '2021-01-10', 1),
    (4, 'AF-9002', 'beneficiario', 'contributivo', DATE '2021-01-10', 1);

INSERT INTO particular (id_paciente, requiere_anticipo, observaciones_pago) VALUES
    (2, FALSE, 'Pago contra factura');

INSERT INTO paciente_convenio (id_paciente, codigo_empleado, cargo_empresa, fecha_vinculacion, id_convenio) VALUES
    (3, 'EMP-778', 'Ingeniero de Sistemas', DATE '2023-02-01', 1);

-- 10. ATENCIONES MÉDICAS (finalizadas, canceladas con motivos y programadas)
INSERT INTO atencion_medica (fecha_atencion, hora_inicio, hora_fin, motivo_consulta, motivo_cancelacion, id_paciente, id_medico, id_consulta, id_especialidad, id_estado)
VALUES
    -- Finalizadas (para H27 ocupación y facturación)
    (CURRENT_DATE - 10, TIME '08:00', TIME '09:30', 'Control general',           NULL, 1, 4, 1, 1, 4),
    (CURRENT_DATE - 8,  TIME '09:30', TIME '11:30', 'Evaluación cardiológica',   NULL, 2, 4, 2, 2, 4),
    (CURRENT_DATE - 6,  TIME '08:00', TIME '10:00', 'Control pediátrico',        NULL, 4, 5, 2, 3, 4),
    (CURRENT_DATE - 5,  TIME '14:00', TIME '15:30', 'Limpieza y valoración',     NULL, 3, 6, 3, 4, 4),
    -- Canceladas con distintos motivos (para H29 tasa de cancelación)
    (CURRENT_DATE - 9,  TIME '10:00', NULL, 'Chequeo de rutina',   'Inconveniente personal del paciente', 2, 4, 1, 1, 5),
    (CURRENT_DATE - 7,  TIME '10:00', NULL, 'Control infantil',    'Cruce de horario laboral',            4, 5, 2, 3, 5),
    (CURRENT_DATE - 4,  TIME '15:30', NULL, 'Revisión dental',     'Inconveniente personal del paciente', 3, 6, 3, 4, 5),
    (CURRENT_DATE - 3,  TIME '16:00', NULL, 'Dolor de muela',      'Reprogramación solicitada',           1, 6, 3, 4, 5),
    -- Programadas (futuras)
    (CURRENT_DATE + 2,  TIME '08:00', NULL, 'Seguimiento anual',   NULL, 1, 4, 1, 1, 1),
    -- Turno sin cita previa (finalizado)
    (CURRENT_DATE - 2,  TIME '11:00', TIME '12:00', 'Fiebre alta', NULL, 2, 4, 4, 1, 4);

INSERT INTO cita (id_atencion, canal_agendamiento, fecha_agendamiento) VALUES
    (1, 'web',        CURRENT_DATE - 15),
    (2, 'telefonico', CURRENT_DATE - 12),
    (3, 'presencial', CURRENT_DATE - 10),
    (4, 'web',        CURRENT_DATE - 8),
    (5, 'telefonico', CURRENT_DATE - 14),
    (6, 'web',        CURRENT_DATE - 11),
    (7, 'presencial', CURRENT_DATE - 9),
    (8, 'web',        CURRENT_DATE - 6),
    (9, 'web',        CURRENT_DATE - 1);

INSERT INTO turno (id_atencion, numero_turno, prioridad, hora_llegada) VALUES
    (10, 1, 'urgente', TIME '10:50');

-- 11. CARGOS, FACTURAS, PAGOS Y DEUDA DE EJEMPLO
INSERT INTO cargo_servicio (fecha_cargo, hora_cargo, cantidad, valor_unitario, id_atencion, id_servicio) VALUES
    (CURRENT_DATE - 10, TIME '09:35', 1, 38000.00, 1, 1),
    (CURRENT_DATE - 8,  TIME '11:35', 1, 85000.00, 2, 3),
    (CURRENT_DATE - 6,  TIME '10:05', 1, 52000.00, 3, 5);

INSERT INTO factura (fecha_emision, hora_emision, valor_consulta, valor_descuento, total_servicios, estado_pago, id_atencion) VALUES
    (CURRENT_DATE - 10, TIME '09:40', 55000.00,  40000.00, 38000.00, 'pagada',    1),
    (CURRENT_DATE - 8,  TIME '11:40', 120000.00, 0.00,     85000.00, 'pendiente', 2),
    (CURRENT_DATE - 5,  TIME '15:40', 75000.00,  15000.00, 0.00,     'pagada',    4);

INSERT INTO pago (fecha_pago, hora_pago, valor_pagado, referencia, numero_factura, id_medio_pago) VALUES
    (CURRENT_DATE - 10, TIME '09:45', 53000.00, 'EF-001',   1, 1),
    (CURRENT_DATE - 5,  TIME '15:45', 60000.00, 'PSE-8891', 3, 4);

INSERT INTO deuda (monto_inicial, saldo_pendiente, fecha_registro, fecha_vencimiento, estado, numero_factura) VALUES
    (205000.00, 205000.00, CURRENT_DATE - 8, CURRENT_DATE - 1, 'vencida', 2);

-- 12. ATENCIONES DEL DÍA (para que agenda, sala de espera y facturación tengan
--     datos el día en que se carga la base). Los identificadores son dinámicos:
--     no se escriben números fijos de atencion_medica.
INSERT INTO atencion_medica (fecha_atencion, hora_inicio, hora_fin, motivo_consulta, id_paciente, id_medico, id_consulta, id_especialidad, id_estado)
SELECT CURRENT_DATE, TIME '08:00', TIME '08:30', 'Consulta de control', p.id_paciente, 4, 1, 1, e.id_estado
FROM paciente p, estado_atencion e
WHERE p.numero_documento = '30010001' AND e.nombre = 'finalizada';

INSERT INTO atencion_medica (fecha_atencion, hora_inicio, hora_fin, motivo_consulta, id_paciente, id_medico, id_consulta, id_especialidad, id_estado)
SELECT CURRENT_DATE, TIME '09:00', TIME '09:30', 'Dolor abdominal', p.id_paciente, 4, 1, 1, e.id_estado
FROM paciente p, estado_atencion e
WHERE p.numero_documento = '30010003' AND e.nombre = 'en curso';

INSERT INTO atencion_medica (fecha_atencion, hora_inicio, motivo_consulta, id_paciente, id_medico, id_consulta, id_especialidad, id_estado)
SELECT CURRENT_DATE, TIME '10:00', 'Fiebre y malestar general', p.id_paciente, 4, 1, 1, e.id_estado
FROM paciente p, estado_atencion e
WHERE p.numero_documento = '30010004' AND e.nombre = 'programada';

INSERT INTO atencion_medica (fecha_atencion, hora_inicio, motivo_consulta, id_paciente, id_medico, id_consulta, id_especialidad, id_estado)
SELECT CURRENT_DATE, TIME '11:00', 'Chequeo de presión', p.id_paciente, 5, 1, 1, e.id_estado
FROM paciente p, estado_atencion e
WHERE p.numero_documento = '30010002' AND e.nombre = 'programada';

INSERT INTO atencion_medica (fecha_atencion, hora_inicio, motivo_consulta, id_paciente, id_medico, id_consulta, id_especialidad, id_estado)
SELECT CURRENT_DATE, TIME '12:00', 'Turno sin cita: dolor lumbar', p.id_paciente, 5, 4, 1, e.id_estado
FROM paciente p, estado_atencion e
WHERE p.numero_documento = '30010001' AND e.nombre = 'en espera';

-- Las programadas de hoy son citas; el turno sin cita lleva su número de turno.
INSERT INTO cita (id_atencion, canal_agendamiento, fecha_agendamiento)
SELECT am.id_atencion, 'telefonico', CURRENT_DATE
FROM atencion_medica am
JOIN paciente p ON p.id_paciente = am.id_paciente
JOIN estado_atencion e ON e.id_estado = am.id_estado
WHERE am.fecha_atencion = CURRENT_DATE AND e.nombre = 'programada'
  AND am.id_atencion NOT IN (SELECT id_atencion FROM cita);

INSERT INTO turno (id_atencion, numero_turno, prioridad, hora_llegada)
SELECT am.id_atencion, 1, 'urgente', TIME '11:50'
FROM atencion_medica am
JOIN paciente p ON p.id_paciente = am.id_paciente
JOIN estado_atencion e ON e.id_estado = am.id_estado
WHERE am.fecha_atencion = CURRENT_DATE AND e.nombre = 'en espera'
  AND p.numero_documento = '30010001'
  AND am.id_atencion NOT IN (SELECT id_atencion FROM turno);

-- Cargo de servicio y factura parcial (con saldo) para la atención en curso.
INSERT INTO cargo_servicio (fecha_cargo, hora_cargo, cantidad, valor_unitario, id_atencion, id_servicio)
SELECT CURRENT_DATE, TIME '09:35', 1, sa.tarifa_actual, am.id_atencion, sa.id_servicio
FROM atencion_medica am
JOIN paciente p ON p.id_paciente = am.id_paciente
JOIN servicio_adicional sa ON sa.nombre = 'Cuadro Hemático'
WHERE am.fecha_atencion = CURRENT_DATE AND p.numero_documento = '30010003';

INSERT INTO factura (fecha_emision, hora_emision, valor_consulta, valor_descuento, total_servicios, estado_pago, id_atencion)
SELECT CURRENT_DATE, TIME '09:40', tc.costo_actual, 15000, 38000, 'parcial', am.id_atencion
FROM atencion_medica am
JOIN paciente p ON p.id_paciente = am.id_paciente
JOIN tipo_consulta tc ON tc.id_consulta = am.id_consulta
WHERE am.fecha_atencion = CURRENT_DATE AND p.numero_documento = '30010003';

INSERT INTO pago (fecha_pago, hora_pago, valor_pagado, referencia, numero_factura, id_medio_pago)
SELECT CURRENT_DATE, TIME '09:45', 20000, 'EF-101', f.numero_factura, mp.id_medio_pago
FROM factura f
JOIN atencion_medica am ON am.id_atencion = f.id_atencion
JOIN paciente p ON p.id_paciente = am.id_paciente
JOIN medio_pago mp ON mp.nombre = 'Efectivo'
WHERE am.fecha_atencion = CURRENT_DATE AND p.numero_documento = '30010003';
