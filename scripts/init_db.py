import os
from pathlib import Path
from dotenv import load_dotenv
import psycopg2
from werkzeug.security import generate_password_hash

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
SQL_FILES = [
    BASE_DIR / "sql" / "01_ddl.sql",
    BASE_DIR / "sql" / "02_vistas.sql",
    BASE_DIR / "sql" / "03_seed.sql",
]

DEMO_PASSWORDS = {
    "admin": "Admin123*",
    "recepcion": "Recep123*",
    "direccion": "Dir123*",
}


def main():
    conn = psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "salud_vital"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "postgres"),
    )
    conn.autocommit = False
    try:
        with conn.cursor() as cur:
            for sql_file in SQL_FILES:
                print(f"Ejecutando {sql_file.name}...")
                cur.execute(sql_file.read_text(encoding="utf-8"))

            for username, raw_pwd in DEMO_PASSWORDS.items():
                cur.execute(
                    "UPDATE usuario_sistema SET password_hash = %s WHERE username = %s;",
                    (generate_password_hash(raw_pwd), username),
                )
        conn.commit()
        print("Base de datos inicializada correctamente.")
        print("Usuarios de prueba: admin / Admin123* | recepcion / Recep123* | direccion / Dir123*")
    except Exception as exc:
        conn.rollback()
        print(f"Error inicializando la base de datos: {exc}")
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()
