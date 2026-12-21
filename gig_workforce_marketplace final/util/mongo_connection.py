"""Creates the activity log: MongoDB when reachable, otherwise a clearly-labelled local file."""
from dao.activity_log_dao import ActivityLogDao
from dao.local_activity_log import LocalFileActivityLog
from exception import DatabaseConnectionException


def create_activity_log(settings):
    """Return (activity_log, description). Never silent about the fallback."""
    try:
        from pymongo import MongoClient
        client = MongoClient(settings.mongo_uri, serverSelectionTimeoutMS=2500)
        client.admin.command("ping")
        dao = ActivityLogDao(client[settings.mongo_database][settings.mongo_collection])
        dao.ensure_indexes()
        return dao, f"MongoDB ({settings.mongo_database}.{settings.mongo_collection})"
    except Exception as exc:  # noqa: BLE001
        if settings.mongo_required:
            raise DatabaseConnectionException(f"MongoDB is required but unavailable: {exc}") from exc
        log = LocalFileActivityLog(settings.activity_fallback_path)
        return log, (f"LOCAL FILE FALLBACK ({settings.activity_fallback_path}) - "
                     f"MongoDB unavailable ({type(exc).__name__})")
