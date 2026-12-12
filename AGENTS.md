# Repository Guidelines

Academic project for **Centro Médico "Salud Vital"** (Bases de Datos, 2026-2): requirements, ER model, relational schema, 3NF verification, hand-written SQL/DDL and a CRUD web app. The frontend is finished; the database layer is pending.

## Project Structure & Module Organization

- `streamlit_app.py` — entry point: `set_page_config`, `login()`, role screens and `st.navigation()`. Screens run via `runpy.run_path()`, so `st.page_link`/`st.switch_page` only accept the `st.Page` objects built here.
- `pages/NN_<Nombre>.py` — one file per screen (1–7 Recepcionista, 8–14 Administrador, 15–17 Dirección); each calls `aviso_sin_datos()`, `guard("<rol>")` and `page_header()`.
- `app/routes.py` — `PAGES`: single source of truth for role → screens, plus `url_path()`.
- `app/auth.py` — session state; `app/ui/layout.py` — `sidebar()`, `guard()`, `aviso_sin_datos()`.
- `app/data/` — `db.py` (connection: `consulta()`, `ejecutar()`, env vars `DB_*`), `repo.py` (hand-written SQL), `contrato.py` (expected shapes). Pages import `from app.data import repo as d`.
- `app/ui/` — `styles.py` (one stylesheet), `components.py` (KPIs, pills, rows, bars).

## Build, Test, and Development Commands

Python + Streamlit with a native driver (`psycopg`) — **no ORM**.

- `pip install -r requirements.txt` — install dependencies.
- `streamlit run streamlit_app.py` — start the app. Until `repo.py` is implemented and the DB is reachable, screens show the "sin conexión" notice and login is refused.
- `psql -U <user> -d salud_vital -f db/schema.sql` — build the database.
- `pytest` — run tests.

Restart Streamlit after editing CSS (`app/ui/styles.py`) or the entry point, since both are cached per server process.

## Coding Style & Naming Conventions

- 4-space indentation; `snake_case` for Python identifiers, tables and columns.
- Tables plural, lowercase (`pacientes`, `citas_medicas`); keys `id_<entidad>` / `id_<referenced>`.
- All SQL parameterized (`%s`); never concatenate user input.
- UI copy and terms in Spanish; keep `st.markdown` HTML on one line.
- `ruff format` / `ruff check`.

## Testing Guidelines

`pytest` tests in `tests/`, named `test_<feature>.py`, covering each story's acceptance criteria — cost/discount calculations, availability slots, occupancy and cancellation reports (guard divide-by-zero). Run `pytest` before a PR, and check login, navigation and logout for all three roles.

## Commit & Pull Request Guidelines

Concise, imperative English commits (`Implement citas by doctor report`). Every member contributes progressive commits; branch per feature (e.g., `ramaCastro`) and open a PR into `main` describing the change, the related story and how it was tested.

## Critical Constraints

The specification forbids ORMs, auto-generated SQL and AI-written DDL/DML/queries. All SQL must be handwritten and explainable line by line at the defense. Declare the RDBMS in the first deliverable (PostgreSQL 15+ in `db.py`).
