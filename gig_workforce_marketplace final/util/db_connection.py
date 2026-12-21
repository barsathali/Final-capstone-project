"""Database access for SQL Server (pyodbc) with a SQLite fallback for local demos/tests.

All SQL in the project uses '?' placeholders and is parameterised; values are never
concatenated into SQL strings.
"""
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal

from exception import DatabaseConnectionException

sqlite3.register_adapter(Decimal, str)


def build_sqlserver_conn_str(settings, database=None):
    password = settings.sql_password.replace("}", "}}")
    return (
        f"DRIVER={{{settings.sql_driver}}};SERVER={settings.sql_server};"
        f"DATABASE={database or settings.sql_database};UID={settings.sql_username};"
        f"PWD={{{password}}};"
        f"TrustServerCertificate={'yes' if settings.sql_trust_server_certificate else 'no'};"
    )


class Tx:
    """A cursor bound to one transaction."""

    def __init__(self, cursor, backend):
        self._cur = cursor
        self._backend = backend

    def execute(self, sql, params=()):
        self._cur.execute(sql, tuple(params))
        return self

    def fetch_all(self, sql, params=()):
        self._cur.execute(sql, tuple(params))
        return [tuple(row) for row in self._cur.fetchall()]

    def fetch_one(self, sql, params=()):
        self._cur.execute(sql, tuple(params))
        row = self._cur.fetchone()
        return tuple(row) if row is not None else None

    def insert(self, sql, params=()):
        """Run an INSERT and return the new identity value."""
        if self._backend == "sqlite":
            self._cur.execute(sql, tuple(params))
            return self._cur.lastrowid
        # One batch so SCOPE_IDENTITY() is in the same scope as the INSERT.
        self._cur.execute("SET NOCOUNT ON; " + sql + "; SELECT CAST(SCOPE_IDENTITY() AS INT);",
                          tuple(params))
        return int(self._cur.fetchone()[0])

    @property
    def rowcount(self):
        return self._cur.rowcount


class Database:
    def __init__(self, settings):
        self.settings = settings
        self.backend = settings.backend
        self._conn = None

    def connect(self):
        try:
            if self.backend == "sqlite":
                os.makedirs(os.path.dirname(self.settings.sqlite_path) or ".", exist_ok=True)
                self._conn = sqlite3.connect(self.settings.sqlite_path, isolation_level=None)
                self._conn.execute("PRAGMA foreign_keys = ON")
            else:
                import pyodbc  # imported lazily so SQLite mode needs no ODBC driver
                self._conn = pyodbc.connect(build_sqlserver_conn_str(self.settings),
                                            autocommit=False, timeout=5)
        except Exception as exc:  # noqa: BLE001
            raise DatabaseConnectionException(
                f"Could not connect to {self.backend}: {exc}") from exc
        return self

    @property
    def integrity_errors(self):
        if self.backend == "sqlite":
            return (sqlite3.IntegrityError,)
        import pyodbc
        return (pyodbc.IntegrityError,)

    def now(self):
        stamp = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
        return stamp.strftime("%Y-%m-%d %H:%M:%S") if self.backend == "sqlite" else stamp

    @contextmanager
    def transaction(self):
        """Commit on success, roll back on ANY exception."""
        if self._conn is None:
            raise DatabaseConnectionException("Database connection is closed.")
        cursor = self._conn.cursor()
        try:
            if self.backend == "sqlite":
                cursor.execute("BEGIN IMMEDIATE")
            yield Tx(cursor, self.backend)
            self._conn.commit()
        except BaseException:
            self._conn.rollback()
            raise
        finally:
            cursor.close()

    def fetch_all(self, sql, params=()):
        with self.transaction() as tx:
            return tx.fetch_all(sql, params)

    def fetch_one(self, sql, params=()):
        with self.transaction() as tx:
            return tx.fetch_one(sql, params)

    def close(self):
        if self._conn is not None:
            self._conn.close()
            self._conn = None
