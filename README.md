# Centro Médico «Salud Vital» — Proyecto Final de Bases de Datos

Aplicación web desarrollada en **Python 3 + Flask + psycopg2** conectada a **PostgreSQL 15+** sin ORM (únicamente consultas SQL parametrizadas).

## Arquitectura

- **Participante 1 – Arquitecto de datos:** esquema en 3FN, vistas de atributos derivados, conexión nativa con `psycopg2`, autenticación con `werkzeug.security` y control de perfiles (H23).
- **Módulo Administrador (H16–H20):** tarifas de consulta, convenios empresariales, especialidades, catálogos y servicios adicionales.
- **Reportes de Dirección (H27 y H29):** ocupación de médicos y tasa de cancelación de citas.

## Estructura

```text
BD-Proyecto-Final/
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
├── run.py
├── scripts/
│   └── init_db.py
├── sql/
│   ├── 01_ddl.sql
│   ├── 02_vistas.sql
│   └── 03_seed.sql
└── app/
    ├── __init__.py
    ├── db.py
    ├── auth.py
    ├── repositories/
    │   ├── __init__.py
    │   ├── admin_repo.py
    │   └── reportes_repo.py
    ├── routes/
    │   ├── __init__.py
    │   ├── auth_routes.py
    │   ├── admin_routes.py
    │   └── reportes_routes.py
    └── templates/
        ├── base.html
        ├── login.html
        ├── dashboard.html
        ├── admin/
        │   ├── tarifas.html
        │   ├── convenios.html
        │   ├── especialidades.html
        │   ├── catalogos.html
        │   └── servicios.html
        └── reportes/
            ├── ocupacion.html
            └── cancelacion.html
```

## Requisitos previos

- PostgreSQL 15 o superior
- Python 3.10 o superior

## Instalación y ejecución desde cero

1. Crear la base de datos en PostgreSQL:

   ```sql
   CREATE DATABASE salud_vital;
   ```

2. Crear entorno virtual e instalar dependencias:

   ```bash
   python -m venv venv
   source venv/bin/activate   # En Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Copiar `.env.example` a `.env` y ajustar las credenciales de PostgreSQL.

4. Ejecutar el inicializador (crea tablas, vistas, datos de prueba y contraseñas cifradas):

   ```bash
   python scripts/init_db.py
   ```

5. Levantar la aplicación:

   ```bash
   python run.py
   ```

Abrir `http://127.0.0.1:5000/login`.

## Credenciales de prueba

| Perfil | Usuario | Contraseña |
| --- | --- | --- |
| Administrador | `admin` | `Admin123*` |
| Recepcionista | `recepcion` | `Recep123*` |
| Dirección | `direccion` | `Dir123*` |

## Historias cubiertas

- **H16:** modificación de tarifas con trazabilidad en `fija_tarifa`.
- **H17:** convenios empresariales con vigencia derivada.
- **H18:** catálogo de especialidades con eliminación restringida.
- **H19:** catálogos de aseguradoras, medios de pago y estados de atención.
- **H20:** servicios adicionales, categorías y tarifas históricas.
- **H23:** autenticación, contraseñas cifradas y roles sin duplicación (rol en `administrativo.nivel_acceso`).
- **H27:** porcentaje de ocupación de médicos con `generate_series` e `ISODOW`.
- **H29:** tasa de cancelación de citas con desglose por motivo.

## Notas de diseño

- El esquema está en **3FN**: los roles viven en `administrativo.nivel_acceso`, los atributos multivaluados en tablas propias y los derivados (`antiguedad`, `edad`, `horas_bloque`, `duracion_minutos`, `vigente`, `valor_total`) se calculan en vistas o consultas.
- Todas las consultas usan marcadores `%s`; no se concatena entrada del usuario en SQL.
- `cargo_servicio.valor_unitario` conserva el precio histórico, por lo que editar la tarifa de un servicio solo afecta cargos futuros.
- El médico 7 del seed no tiene bloques de horario a propósito, para validar el caso `sin horario` de H27 sin división por cero.
