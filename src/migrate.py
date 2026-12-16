from datetime import datetime, timezone
from pathlib import Path
import sqlite3


def run_migrations(conn: sqlite3.Connection, migrations_dir: Path) -> list[str]:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migration (
            version TEXT PRIMARY KEY,
            applied_at TEXT NOT NULL
        )
        """
    )
    applied_rows = conn.execute("SELECT version FROM schema_migration").fetchall()
    applied_versions = {row[0] for row in applied_rows}

    newly_applied: list[str] = []
    sql_files = sorted(migrations_dir.glob("*.sql"))

    for sql_file in sql_files:
        version = sql_file.stem
        if version in applied_versions:
            continue

        sql_script = sql_file.read_text(encoding="utf-8")
        now_iso = datetime.now(timezone.utc).isoformat()

        with conn:
            conn.executescript(sql_script)
            conn.execute(
                "INSERT OR IGNORE INTO schema_migration (version, applied_at) VALUES (?, ?)",
                (version, now_iso),
            )
        newly_applied.append(version)

    return newly_applied