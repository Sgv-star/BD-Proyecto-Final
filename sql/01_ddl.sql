-- ============================================================================
-- CENTRO MÉDICO «SALUD VITAL» - SCRIPT DDL COMPLETO (PostgreSQL 15+)
-- Participante 1: Arquitecto de datos
-- Ejecutable desde cero sin errores.
-- ============================================================================

DROP SCHEMA IF EXISTS public CASCADE;
CREATE SCHEMA public;

-- 1. PERSONAL Y JERARQUÍA (Personal -> administrativo, medico)
CREATE TABLE personal (
    id_personal      SERIAL PRIMARY KEY,
    tipo_documento   VARCHAR(3)   NOT NULL CHECK (tipo_documento IN ('CC', 'CE', 'PA')),
    numero_documento VARCHAR(15)  NOT NULL,
    primer_nombre    VARCHAR(40)  NOT NULL,
    segundo_nombre   VARCHAR(40),
    primer_apellido  VARCHAR(40)  NOT NULL,
    segundo_apellido VARCHAR(40),
    correo           VARCHAR(120),
    fecha_ingreso    DATE         NOT NULL,
    estado_laboral   VARCHAR(10)  NOT NULL DEFAULT 'activo'
                     CHECK (estado_laboral IN ('activo', 'inactivo', 'retirado')),
    id_supervisor    INTEGER      REFERENCES personal(id_personal),
    CONSTRAINT uq_personal_doc UNIQUE (tipo_documento, numero_documento),
    CONSTRAINT ck_personal_supervisor CHECK (id_supervisor <> id_personal)
);

CREATE TABLE personal_telefono (
    id_personal INTEGER     NOT NULL REFERENCES personal(id_personal) ON DELETE CASCADE,
    telefono    VARCHAR(15) NOT NULL CHECK (char_length(telefono) >= 7),
    PRIMARY KEY (id_personal, telefono)
);

CREATE TABLE administrativo (
    id_personal  INTEGER     PRIMARY KEY REFERENCES personal(id_personal),
    cargo        VARCHAR(50) NOT NULL,
    nivel_acceso VARCHAR(15) NOT NULL
                 CHECK (nivel_acceso IN ('recepcionista', 'administrador', 'direccion'))
);

CREATE TABLE medico (
    id_personal     INTEGER     PRIMARY KEY REFERENCES personal(id_personal),
    registro_medico VARCHAR(20) NOT NULL UNIQUE,
    consultorio     VARCHAR(10) NOT NULL
);

-- Tabla de autenticación (H23) en 3FN: el rol vive en administrativo.nivel_acceso
CREATE TABLE usuario_sistema (
    id_usuario    SERIAL PRIMARY KEY,
    username      VARCHAR(40)  NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    estado        VARCHAR(10)  NOT NULL DEFAULT 'activo'
                  CHECK (estado IN ('activo', 'inactivo')),
    id_personal   INTEGER      NOT NULL UNIQUE REFERENCES administrativo(id_personal)
);

-- 2. ESPECIALIDADES, HORARIOS Y TARIFAS DE CONSULTA
CREATE TABLE especialidad (
    id_especialidad SERIAL PRIMARY KEY,
    nombre          VARCHAR(60)  NOT NULL UNIQUE,
    descripcion     VARCHAR(255),
    estado          VARCHAR(10)  NOT NULL DEFAULT 'activo'
                    CHECK (estado IN ('activo', 'inactivo'))
);

CREATE TABLE medico_especialidad (
    id_medico       INTEGER NOT NULL REFERENCES medico(id_personal),
    id_especialidad INTEGER NOT NULL REFERENCES especialidad(id_especialidad),
    PRIMARY KEY (id_medico, id_especialidad)
);

CREATE TABLE horario_medico (
    id_horario  SERIAL PRIMARY KEY,
    id_medico   INTEGER     NOT NULL REFERENCES medico(id_personal),
    nro_bloque  INTEGER     NOT NULL CHECK (nro_bloque > 0),
    dia_semana  VARCHAR(10) NOT NULL
                CHECK (dia_semana IN ('lunes','martes','miercoles','jueves','viernes','sabado','domingo')),
    hora_inicio TIME        NOT NULL,
    hora_fin    TIME        NOT NULL,
    estado      VARCHAR(10) NOT NULL DEFAULT 'activo'
                CHECK (estado IN ('activo', 'inactivo')),
    CONSTRAINT ck_horario_horas CHECK (hora_fin > hora_inicio),
    CONSTRAINT uq_medico_bloque UNIQUE (id_medico, nro_bloque)
);

CREATE TABLE tipo_consulta (
    id_consulta  SERIAL PRIMARY KEY,
    nombre       VARCHAR(50)    NOT NULL UNIQUE,
    descripcion  VARCHAR(255),
    costo_actual NUMERIC(12, 2) NOT NULL CHECK (costo_actual > 0),
    estado       VARCHAR(10)    NOT NULL DEFAULT 'activo'
                 CHECK (estado IN ('activo', 'inactivo'))
);

CREATE TABLE fija_tarifa (
    id_fija_tarifa    SERIAL PRIMARY KEY,
    id_administrativo INTEGER        NOT NULL REFERENCES administrativo(id_personal),
    id_consulta       INTEGER        NOT NULL REFERENCES tipo_consulta(id_consulta),
    tarifa_fija       NUMERIC(12, 2) NOT NULL CHECK (tarifa_fija > 0),
    fecha_fijacion    TIMESTAMP      NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 3. CONVENIOS Y ASEGURADORAS (3FN: empresa_convenio separada de convenio)
CREATE TABLE empresa_convenio (
    nit_empresa          VARCHAR(20)  PRIMARY KEY,
    razon_social_empresa VARCHAR(120) NOT NULL
);

CREATE TABLE convenio (
    id_convenio          SERIAL PRIMARY KEY,
    nit_empresa          VARCHAR(20)   NOT NULL REFERENCES empresa_convenio(nit_empresa),
    porcentaje_descuento NUMERIC(5, 2) NOT NULL
                         CHECK (porcentaje_descuento >= 0 AND porcentaje_descuento <= 100),
    beneficios           VARCHAR(255)  NOT NULL,
    fecha_inicio         DATE          NOT NULL,
    fecha_fin            DATE          NOT NULL,
    estado               VARCHAR(10)   NOT NULL DEFAULT 'activo'
                         CHECK (estado IN ('activo', 'inactivo')),
    id_administrativo    INTEGER       NOT NULL REFERENCES administrativo(id_personal),
    CONSTRAINT ck_convenio_fechas CHECK (fecha_fin >= fecha_inicio)
);

CREATE TABLE aseguradora (
    id_aseguradora       SERIAL PRIMARY KEY,
    nit                  VARCHAR(20)    NOT NULL UNIQUE,
    razon_social         VARCHAR(120)   NOT NULL,
    porcentaje_cobertura NUMERIC(5, 2)  NOT NULL
                         CHECK (porcentaje_cobertura >= 0 AND porcentaje_cobertura <= 100),
    valor_copago         NUMERIC(12, 2) NOT NULL CHECK (valor_copago >= 0),
    estado               VARCHAR(10)    NOT NULL DEFAULT 'activo'
                         CHECK (estado IN ('activo', 'inactivo'))
);

CREATE TABLE aseguradora_telefono (
    id_aseguradora    INTEGER     NOT NULL REFERENCES aseguradora(id_aseguradora) ON DELETE CASCADE,
    telefono_contacto VARCHAR(15) NOT NULL CHECK (char_length(telefono_contacto) >= 7),
    PRIMARY KEY (id_aseguradora, telefono_contacto)
);

-- 4. PACIENTES Y JERARQUÍA (Paciente -> afiliado, particular, paciente_convenio)
CREATE TABLE paciente (
    id_paciente      SERIAL PRIMARY KEY,
    tipo_documento   VARCHAR(3)   NOT NULL CHECK (tipo_documento IN ('CC', 'TI', 'CE', 'PA', 'RC')),
    numero_documento VARCHAR(15)  NOT NULL,
    primer_nombre    VARCHAR(40)  NOT NULL,
    segundo_nombre   VARCHAR(40),
    primer_apellido  VARCHAR(40)  NOT NULL,
    segundo_apellido VARCHAR(40),
    nacimiento       DATE         NOT NULL,
    sexo             CHAR(1)      NOT NULL CHECK (sexo IN ('M', 'F', 'O')),
    correo           VARCHAR(120),
    via              VARCHAR(80),
    barrio           VARCHAR(60),
    municipio        VARCHAR(60),
    fecha_registro   DATE         NOT NULL DEFAULT CURRENT_DATE,
    id_codeudor      INTEGER      REFERENCES paciente(id_paciente),
    CONSTRAINT uq_paciente_doc UNIQUE (tipo_documento, numero_documento),
    CONSTRAINT ck_paciente_nacimiento CHECK (nacimiento <= fecha_registro),
    CONSTRAINT ck_paciente_codeudor CHECK (id_codeudor <> id_paciente)
);

CREATE TABLE paciente_telefono (
    id_paciente INTEGER     NOT NULL REFERENCES paciente(id_paciente) ON DELETE CASCADE,
    telefono    VARCHAR(15) NOT NULL CHECK (char_length(telefono) >= 7),
    PRIMARY KEY (id_paciente, telefono)
);

CREATE TABLE afiliado (
    id_paciente       INTEGER     PRIMARY KEY REFERENCES paciente(id_paciente),
    numero_afiliacion VARCHAR(20) NOT NULL,
    tipo_afiliacion   VARCHAR(15) NOT NULL CHECK (tipo_afiliacion IN ('cotizante', 'beneficiario')),
    regimen           VARCHAR(15) NOT NULL CHECK (regimen IN ('contributivo', 'subsidiado', 'especial')),
    fecha_afiliacion  DATE        NOT NULL,
    id_aseguradora    INTEGER     NOT NULL REFERENCES aseguradora(id_aseguradora),
    CONSTRAINT uq_afiliado_num UNIQUE (id_aseguradora, numero_afiliacion)
);

CREATE TABLE particular (
    id_paciente       INTEGER PRIMARY KEY REFERENCES paciente(id_paciente),
    requiere_anticipo BOOLEAN NOT NULL DEFAULT FALSE,
    observaciones_pago VARCHAR(255)
);

CREATE TABLE paciente_convenio (
    id_paciente       INTEGER     PRIMARY KEY REFERENCES paciente(id_paciente),
    codigo_empleado   VARCHAR(20) NOT NULL,
    cargo_empresa     VARCHAR(60),
    fecha_vinculacion DATE        NOT NULL,
    id_convenio       INTEGER     NOT NULL REFERENCES convenio(id_convenio),
    CONSTRAINT uq_paciente_convenio_cod UNIQUE (id_convenio, codigo_empleado)
);

-- 5. ATENCIÓN MÉDICA Y JERARQUÍA (atencion_medica -> cita, turno)
CREATE TABLE estado_atencion (
    id_estado   SERIAL PRIMARY KEY,
    nombre      VARCHAR(20)  NOT NULL UNIQUE,
    descripcion VARCHAR(255),
    estado      VARCHAR(10)  NOT NULL DEFAULT 'activo'
                CHECK (estado IN ('activo', 'inactivo'))
);

CREATE TABLE atencion_medica (
    id_atencion        SERIAL PRIMARY KEY,
    fecha_atencion     DATE         NOT NULL,
    hora_inicio        TIME         NOT NULL,
    hora_fin           TIME,
    motivo_consulta    VARCHAR(255),
    motivo_cancelacion VARCHAR(255),
    id_paciente        INTEGER      NOT NULL REFERENCES paciente(id_paciente),
    id_medico          INTEGER      NOT NULL REFERENCES medico(id_personal),
    id_consulta        INTEGER      NOT NULL REFERENCES tipo_consulta(id_consulta),
    id_especialidad    INTEGER      REFERENCES especialidad(id_especialidad),
    id_estado          INTEGER      NOT NULL REFERENCES estado_atencion(id_estado),
    CONSTRAINT ck_atencion_horas CHECK (hora_fin IS NULL OR hora_fin > hora_inicio)
);

CREATE TABLE cita (
    id_atencion        INTEGER     PRIMARY KEY REFERENCES atencion_medica(id_atencion),
    canal_agendamiento VARCHAR(15) NOT NULL
                       CHECK (canal_agendamiento IN ('presencial', 'telefonico', 'web')),
    fecha_agendamiento DATE        NOT NULL DEFAULT CURRENT_DATE
);

CREATE TABLE turno (
    id_atencion  INTEGER     PRIMARY KEY REFERENCES atencion_medica(id_atencion),
    numero_turno INTEGER     NOT NULL CHECK (numero_turno > 0),
    prioridad    VARCHAR(10) NOT NULL CHECK (prioridad IN ('normal', 'urgente')),
    hora_llegada TIME        NOT NULL
);

-- 6. SERVICIOS ADICIONALES, FACTURACIÓN, PAGOS Y DEUDAS
CREATE TABLE categoria_servicio (
    id_categoria_servicio SERIAL PRIMARY KEY,
    nombre                VARCHAR(60)  NOT NULL UNIQUE,
    descripcion           VARCHAR(255),
    estado                VARCHAR(10)  NOT NULL DEFAULT 'activo'
                          CHECK (estado IN ('activo', 'inactivo'))
);

CREATE TABLE servicio_adicional (
    id_servicio           SERIAL PRIMARY KEY,
    nombre                VARCHAR(80)    NOT NULL UNIQUE,
    descripcion           VARCHAR(255),
    tarifa_actual         NUMERIC(12, 2) NOT NULL CHECK (tarifa_actual > 0),
    estado                VARCHAR(10)    NOT NULL DEFAULT 'activo'
                          CHECK (estado IN ('activo', 'inactivo')),
    id_categoria_servicio INTEGER        NOT NULL REFERENCES categoria_servicio(id_categoria_servicio)
);

CREATE TABLE cargo_servicio (
    numero_cargo   SERIAL PRIMARY KEY,
    fecha_cargo    DATE           NOT NULL DEFAULT CURRENT_DATE,
    hora_cargo     TIME           NOT NULL DEFAULT CURRENT_TIME,
    cantidad       INTEGER        NOT NULL CHECK (cantidad > 0),
    valor_unitario NUMERIC(12, 2) NOT NULL CHECK (valor_unitario > 0),
    id_atencion    INTEGER        NOT NULL REFERENCES atencion_medica(id_atencion),
    id_servicio    INTEGER        NOT NULL REFERENCES servicio_adicional(id_servicio)
);

CREATE TABLE factura (
    numero_factura  SERIAL PRIMARY KEY,
    fecha_emision   DATE           NOT NULL DEFAULT CURRENT_DATE,
    hora_emision    TIME           NOT NULL DEFAULT CURRENT_TIME,
    valor_consulta  NUMERIC(12, 2) NOT NULL CHECK (valor_consulta >= 0),
    valor_descuento NUMERIC(12, 2) NOT NULL DEFAULT 0,
    total_servicios NUMERIC(12, 2) NOT NULL DEFAULT 0 CHECK (total_servicios >= 0),
    estado_pago     VARCHAR(10)    NOT NULL
                    CHECK (estado_pago IN ('pagada', 'parcial', 'pendiente')),
    id_atencion     INTEGER        NOT NULL UNIQUE REFERENCES atencion_medica(id_atencion),
    CONSTRAINT ck_factura_descuento CHECK (valor_descuento >= 0 AND valor_descuento <= valor_consulta)
);

CREATE TABLE medio_pago (
    id_medio_pago SERIAL PRIMARY KEY,
    nombre        VARCHAR(40)  NOT NULL UNIQUE,
    descripcion   VARCHAR(255),
    estado        VARCHAR(10)  NOT NULL DEFAULT 'activo'
                  CHECK (estado IN ('activo', 'inactivo'))
);

CREATE TABLE pago (
    numero_pago    SERIAL PRIMARY KEY,
    fecha_pago     DATE           NOT NULL DEFAULT CURRENT_DATE,
    hora_pago      TIME           NOT NULL DEFAULT CURRENT_TIME,
    valor_pagado   NUMERIC(12, 2) NOT NULL CHECK (valor_pagado > 0),
    referencia     VARCHAR(60),
    numero_factura INTEGER        NOT NULL REFERENCES factura(numero_factura),
    id_medio_pago  INTEGER        NOT NULL REFERENCES medio_pago(id_medio_pago)
);

CREATE TABLE deuda (
    id_deuda          SERIAL PRIMARY KEY,
    monto_inicial     NUMERIC(12, 2) NOT NULL CHECK (monto_inicial > 0),
    saldo_pendiente   NUMERIC(12, 2) NOT NULL,
    fecha_registro    DATE           NOT NULL DEFAULT CURRENT_DATE,
    fecha_vencimiento DATE           NOT NULL,
    estado            VARCHAR(10)    NOT NULL DEFAULT 'vigente'
                      CHECK (estado IN ('vigente', 'saldada', 'vencida')),
    numero_factura    INTEGER        NOT NULL UNIQUE REFERENCES factura(numero_factura),
    CONSTRAINT ck_deuda_saldo CHECK (saldo_pendiente >= 0 AND saldo_pendiente <= monto_inicial),
    CONSTRAINT ck_deuda_fechas CHECK (fecha_vencimiento >= fecha_registro)
);

-- Índices para optimizar consultas y reportes
CREATE INDEX idx_atencion_fecha ON atencion_medica(fecha_atencion);
CREATE INDEX idx_atencion_medico ON atencion_medica(id_medico);
CREATE INDEX idx_atencion_estado ON atencion_medica(id_estado);
CREATE INDEX idx_horario_medico ON horario_medico(id_medico, dia_semana);
CREATE INDEX idx_cargo_atencion ON cargo_servicio(id_atencion);
