"""MongoDB activity log (audit trail). SQL Server stays the source of truth.

Document shape:
    {operation, record_id, entity, performed_by, occurred_at (UTC), details{}}
"""
from datetime import datetime, timezone
from decimal import Decimal


def _clean(value):
    """BSON cannot store Decimal; money is kept as a string in the audit trail."""
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, dict):
        return {k: _clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean(v) for v in value]
    return value


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)


class ActivityLogDao:
    """All MongoDB access lives in this class (insert, find by id, date range, aggregate)."""

    def __init__(self, collection):
        self._col = collection

    def ensure_indexes(self):
        self._col.create_index("record_id")
        self._col.create_index("occurred_at")
        self._col.create_index("operation")

    def log(self, operation, record_id, performed_by, details=None, entity=None):
        doc = {
            "operation": operation,
            "record_id": record_id,
            "entity": entity,
            "performed_by": performed_by,
            "occurred_at": utc_now(),
            "details": _clean(details or {}),
        }
        return str(self._col.insert_one(doc).inserted_id)

    def find_by_record(self, record_id, entity=None):
        query = {"record_id": record_id}
        if entity:
            query["entity"] = entity
        return list(self._col.find(query, {"_id": 0}).sort("occurred_at", 1))

    def find_by_date_range(self, start, end):
        """Entries with start <= occurred_at < end."""
        query = {"occurred_at": {"$gte": start, "$lt": end}}
        return list(self._col.find(query, {"_id": 0}).sort("occurred_at", 1))

    def count_by_operation(self):
        pipeline = [
            {"$group": {"_id": "$operation", "count": {"$sum": 1}}},
            {"$sort": {"count": -1, "_id": 1}},
        ]
        return [{"operation": d["_id"], "count": d["count"]} for d in self._col.aggregate(pipeline)]

    def recent(self, limit=10):
        return list(self._col.find({}, {"_id": 0}).sort("occurred_at", -1).limit(limit))

    def total(self):
        return self._col.count_documents({})
