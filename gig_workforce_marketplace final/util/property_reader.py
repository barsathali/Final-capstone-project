"""Reads config/config.ini (plus environment overrides) into a Settings object."""
import configparser
import os
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path

from exception import ValidationException

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = PROJECT_ROOT / "config" / "config.ini"

# PLACEHOLDER tiers: the case-study brief gives no numbers. Confirm with the trainer
# and edit [commission_tiers] in config.ini. Format: lifetime_earnings_from = rate
DEFAULT_TIERS = [
    (Decimal("0"), Decimal("0.20")),
    (Decimal("100000"), Decimal("0.15")),
    (Decimal("250000"), Decimal("0.10")),
]


def _flag(value):
    return str(value).strip().lower() in ("1", "true", "yes", "y", "on")


@dataclass
class Settings:
    backend: str = "sqlserver"
    sqlite_path: str = str(PROJECT_ROOT / "data" / "gig_marketplace.db")
    sql_server: str = "localhost,1433"
    sql_database: str = "GigWorkforceDB"
    sql_username: str = ""
    sql_password: str = ""
    sql_driver: str = "ODBC Driver 18 for SQL Server"
    sql_trust_server_certificate: bool = True
    mongo_uri: str = "mongodb://localhost:27017/"
    mongo_database: str = "gig_workforce_audit"
    mongo_collection: str = "activity_log"
    mongo_required: bool = False
    activity_fallback_path: str = str(PROJECT_ROOT / "data" / "activity_log.jsonl")
    commission_tiers: list = field(default_factory=lambda: list(DEFAULT_TIERS))

    @classmethod
    def load(cls, path=None):
        settings = cls()
        path = Path(path or os.environ.get("GIG_CONFIG") or DEFAULT_CONFIG)
        if path.exists():
            parser = configparser.ConfigParser(interpolation=None)
            parser.read(path, encoding="utf-8")
            app = parser["app"] if parser.has_section("app") else {}
            settings.backend = app.get("backend", settings.backend)
            if parser.has_section("sqlite"):
                rel = parser["sqlite"].get("path", "")
                if rel:
                    p = Path(rel)
                    settings.sqlite_path = str(p if p.is_absolute() else PROJECT_ROOT / p)
            if parser.has_section("sqlserver"):
                s = parser["sqlserver"]
                settings.sql_server = s.get("server", settings.sql_server)
                settings.sql_database = s.get("database", settings.sql_database)
                settings.sql_username = s.get("username", settings.sql_username)
                settings.sql_password = s.get("password", settings.sql_password)
                settings.sql_driver = s.get("driver", settings.sql_driver)
                settings.sql_trust_server_certificate = _flag(
                    s.get("trust_server_certificate", "yes"))
            if parser.has_section("mongodb"):
                m = parser["mongodb"]
                settings.mongo_uri = m.get("uri", settings.mongo_uri)
                settings.mongo_database = m.get("database", settings.mongo_database)
                settings.mongo_collection = m.get("collection", settings.mongo_collection)
                settings.mongo_required = _flag(m.get("required", "no"))
            if parser.has_section("commission_tiers"):
                tiers = []
                for key, value in parser["commission_tiers"].items():
                    try:
                        tiers.append((Decimal(key.strip()), Decimal(value.strip())))
                    except InvalidOperation:
                        raise ValidationException(
                            f"Bad commission tier in config: '{key} = {value}'") from None
                settings.commission_tiers = sorted(tiers)
        # Environment overrides keep secrets out of files.
        settings.backend = os.environ.get("GIG_BACKEND", settings.backend).lower()
        settings.sql_password = os.environ.get("GIG_SQL_PASSWORD", settings.sql_password)
        settings.mongo_uri = os.environ.get("GIG_MONGO_URI", settings.mongo_uri)
        settings.validate()
        return settings

    def validate(self):
        if self.backend not in ("sqlserver", "sqlite"):
            raise ValidationException("backend must be 'sqlserver' or 'sqlite'.")
        tiers = sorted(self.commission_tiers)
        if not tiers or tiers[0][0] != 0:
            raise ValidationException("Commission tiers must start at lifetime earnings 0.")
        for _, rate in tiers:
            if not Decimal("0") <= rate <= Decimal("1"):
                raise ValidationException("Commission rates must be between 0 and 1.")
        self.commission_tiers = tiers
