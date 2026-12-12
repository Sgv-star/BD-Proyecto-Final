# BD-Proyecto-Final — Centro Médico «Salud Vital»

Proyecto final de la asignatura **Bases de Datos**. Es una aplicación web para la
gestión de un centro médico: agenda de citas, atención de pacientes, facturación,
cartera y personal, con una base de datos **PostgreSQL** y consultas **SQL
escritas a mano** (sin ORM y sin generadores automáticos, como pide la guía).

Tecnologías: PostgreSQL 15 o superior, Python 3.11 o superior, Streamlit
(interfaz web) y psycopg 3 (conexión a la base de datos).

---

## 1. Qué es el proyecto

El centro médico maneja tres tipos de personas y un flujo de trabajo diario:

- **Pacientes** — particulares, afiliados a una EPS (con copago) o empleados con
  convenio de empresa (con descuento y vigencia).
- **Médicos** — con especialidades, consultorio y bloques de horario semanales.
- **Personal administrativo** — con cargo, supervisor y nivel de acceso al sistema.

El flujo diario es: se agenda una cita (o llega el paciente sin cita y se le da
un turno) → el paciente pasa a la sala de espera → se atiende → se le agregan
servicios adicionales → se emite la factura → si no paga, queda una deuda con
saldo a cargo de un titular y sus codeudores. La dirección del centro consulta
informes de ingresos, ocupación médica y cancelaciones.

## 2. Qué se ve al abrir la página

Al entrar a `http://localhost:8501` aparece la pantalla de inicio de sesión (el
sistema **no** muestra datos sin autenticarse). Hay tres cuentas, una por perfil,
y **cada perfil ve únicamente sus pantallas**:

| Perfil | Usuario | Contraseña | Pantallas |
|---|---|---|---|
| Recepcionista | `recepcion` | `Recepcion2026*` | Agenda, Citas, Sala de espera, Pacientes, Costos y tarifas, Facturación, Deudas |
| Administrador | `admin` | `Admin2026*` | Tarifas, Convenios, Catálogos, Servicios, Personal, Horarios, Usuarios |
| Dirección | `direccion` | `Direccion2026*` | Resumen, Informes, Estadísticas |

Esas cuentas son solo para probar el sistema: las contraseñas se guardan en la
base de datos como hash scrypt, nunca en texto plano.

El menú lateral cambia según el perfil, se puede colapsar y volver a abrir en
cualquier momento, y termina con el botón **Cerrar sesión**. Al pie indica si la
conexión con la base de datos está activa.

### Sobre las consultas: estado actual

Las consultas SQL de `app/data/repo.py` **están en construcción por el equipo**.
Cada función de ese archivo tiene su firma, su documentación (qué debe devolver)
y un `raise NotImplementedError` que hay que reemplazar por el `SELECT` real.

Mientras una consulta no esté escrita, la pantalla que la necesita **no se
rompe**: muestra un aviso como *«Consulta pendiente de implementar: …»* y se
detiene. Lo mismo en el login: si `autenticar()` todavía no está implementada,
el ingreso avisa con un mensaje claro en lugar de un error.

Es decir, hoy se puede ver **toda la interfaz** (diseño, menús, formularios y
navegación por los tres perfiles); los datos comienzan a aparecer a medida que
el equipo completa las consultas. Cuando estén todas, cada pantalla mostrará la
información real de la base de datos.

## 3. Cómo ejecutarlo

### 3.0 Si ya tienes todo instalado (base creada, `.env` y dependencias)

En la terminal, dentro de la carpeta del proyecto, basta con un comando:

```bash
python -m streamlit run streamlit_app.py
```

Y abrir `http://localhost:8501`. Los pasos 3.1 a 3.5 son para quien lo ejecuta
por primera vez en un equipo nuevo.

### 3.1 Requisitos

- **PostgreSQL** 15 o superior, instalado y en ejecución.
- **Python** 3.11 o superior (`python --version`).
- El proyecto descargado en tu máquina.

### 3.2 Crear la base de datos y cargar los datos

Abre una terminal en la carpeta del proyecto y ejecuta los scripts **en este
orden**. Ojo: `01_ddl.sql` borra y recrea el esquema `public`, así que no lo
corras contra una base con datos que quieras conservar.

```bash
psql -U postgres -c "CREATE DATABASE salud_vital;"

psql -U postgres -d salud_vital -f sql/01_ddl.sql        # tablas, restricciones e índices
psql -U postgres -d salud_vital -f sql/02_vistas.sql     # vistas con los atributos derivados
psql -U postgres -d salud_vital -f sql/03_seed.sql       # datos de prueba
psql -U postgres -d salud_vital -f sql/04_usuarios.sql   # contraseñas de las 3 cuentas
```

En Windows, si `psql` no está en el PATH, usa la ruta completa:

```bash
"/c/Program Files/PostgreSQL/18/bin/psql.exe" -U postgres -d salud_vital -f sql/01_ddl.sql
```

### 3.3 Configurar la conexión

Copia el archivo de ejemplo y completa la contraseña de tu usuario de PostgreSQL:

```bash
cp .env.example .env
```

```ini
# .env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=salud_vital
DB_USER=postgres
DB_PASSWORD=tu_contraseña
```

El archivo `.env` **no se sube al repositorio** (está en `.gitignore`): cada
integrante crea el suyo.

### 3.4 Instalar dependencias

Se recomienda usar un entorno virtual:

```bash
python -m venv .venv
```

```bash
# Windows (Git Bash)
source .venv/Scripts/activate
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# Linux / macOS
source .venv/bin/activate
```

```bash
pip install -r requirements.txt
```

### 3.5 Arrancar la aplicación

```bash
python -m streamlit run streamlit_app.py
```

Se abre el navegador en `http://localhost:8501`. Si no se abre solo, entra a esa
dirección a mano. Para detenerla, presiona `Ctrl+C` en la terminal.

> Si escribes solo `streamlit run streamlit_app.py` y la terminal responde
> `command not found` (o *«no se reconoce como un comando»*), usa la forma
> `python -m streamlit`, que funciona aunque el ejecutable no esté en el PATH.

Si la barra lateral indica *«Sin conexión a la base de datos»*, revisa que el
servicio de PostgreSQL esté en ejecución y que los datos del `.env` sean
correctos.

## 4. Estructura del proyecto

```
streamlit_app.py        Punto de entrada: login, registro de páginas y navegación
app/
  routes.py             Qué pantallas ve cada perfil
  auth.py               Inicio y cierre de sesión
  data/db.py            Conexión a PostgreSQL (lectura del .env)
  data/repo.py          Consultas SQL del sistema (en construcción por el equipo)
  ui/                   Estilos, componentes y barra lateral
pages/                  Una pantalla por archivo (1_Agenda.py … 17_Estadisticas.py)
sql/
  01_ddl.sql            Creación de tablas, llaves y restricciones
  02_vistas.sql         Vistas (agenda del día, facturas, horarios, convenios…)
  03_seed.sql           Datos de prueba
  04_usuarios.sql       Contraseñas (hash) de las cuentas del sistema
Esquema_y_Normalizacion.docx   Transformación del MER al relacional y verificación de 3FN
MER.pdf                 Modelo entidad-relación
Historias.txt           Historias de usuario con criterios de aceptación
```
