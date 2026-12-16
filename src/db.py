from pathlib import Path
import sqlite3
from src.migrate import run_migrations


BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "data" / "gear.db"
MIGRATIONS_DIR = BASE_DIR / "migrations"


def get_connection(db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    run_migrations(conn, MIGRATIONS_DIR)
    return conn