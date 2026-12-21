"""Create (or reset) the database: schema -> seed data -> views.

    python -m util.db_setup               # use backend from config.ini
    python -m util.db_setup --backend sqlite
    python -m util.db_setup --no-seed     # empty schema only
"""
import argparse
import os
import re
import sqlite3
import sys

from exception import DatabaseConnectionException
from util.db_connection import build_sqlserver_conn_str
from util.property_reader import PROJECT_ROOT, Settings

DB_DIR = PROJECT_ROOT / "database"
_GO = re.compile(r"^\s*GO\s*$", re.IGNORECASE | re.MULTILINE)


def split_batches(script):
    return [b.strip() for b in _GO.split(script) if b.strip()]


def _scripts(backend, seed):
    if backend == "sqlite":
        files = [DB_DIR / "sqlite" / "01_schema_sqlite.sql"]
        if seed:
            files.append(DB_DIR / "02_seed_data.sql")
        files.append(DB_DIR / "sqlite" / "03_views_sqlite.sql")
    else:
        files = [DB_DIR / "01_create_schema.sql"]
        if seed:
            files.append(DB_DIR / "02_seed_data.sql")
        files.append(DB_DIR / "03_views_and_reports.sql")
    return files


def run_setup(settings, seed=True, reset=True):
    if settings.backend == "sqlite":
        path = settings.sqlite_path
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        if reset and os.path.exists(path):
            os.remove(path)
        conn = sqlite3.connect(path)
        try:
            for file in _scripts("sqlite", seed):
                conn.executescript(file.read_text(encoding="utf-8"))
            conn.commit()
        finally:
            conn.close()
        return path
    if not re.fullmatch(r"[A-Za-z0-9_]+", settings.sql_database):
        raise DatabaseConnectionException("Database name may only contain letters, digits and _.")
    try:
        import pyodbc
        conn = pyodbc.connect(build_sqlserver_conn_str(settings, "master"),
                              autocommit=True, timeout=10)
    except Exception as exc:  # noqa: BLE001
        raise DatabaseConnectionException(f"Could not connect to SQL Server: {exc}") from exc
    try:
        cursor = conn.cursor()
        for file in _scripts("sqlserver", seed):
            text = file.read_text(encoding="utf-8").replace("GigWorkforceDB", settings.sql_database)
            for batch in split_batches(text):
                cursor.execute(batch)
                while cursor.nextset():  # drain any result sets (example SELECTs)
                    pass
    finally:
        conn.close()
    return f"{settings.sql_server}/{settings.sql_database}"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Create or reset the marketplace database.")
    parser.add_argument("--backend", choices=["sqlserver", "sqlite"])
    parser.add_argument("--config")
    parser.add_argument("--no-seed", action="store_true", help="create empty tables only")
    args = parser.parse_args(argv)
    settings = Settings.load(args.config)
    if args.backend:
        settings.backend = args.backend
    try:
        target = run_setup(settings, seed=not args.no_seed)
    except DatabaseConnectionException as exc:
        print(f"[ERROR] {exc}")
        return 2
    print(f"[OK] {settings.backend} database ready: {target}"
          f"{' (schema only)' if args.no_seed else ' (schema + seed data + views)'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
