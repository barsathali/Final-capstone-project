"""Fallback activity log (JSON lines file) used only when MongoDB is unreachable.

It exposes the same methods as ActivityLogDao so the service never cares which one it has.
"""
import json
import os
from collections import Counter
from datetime import datetime

from dao.activity_log_dao import _clean, utc_now

_FMT = "%Y-%m-%dT%H:%M:%S"


class LocalFileActivityLog:
    def __init__(self, path):
        self._path = path
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)

    def _read(self):
        if not os.path.exists(self._path):
            return []
        docs = []
        with open(self._path, encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    doc = json.loads(line)
                    doc["occurred_at"] = datetime.strptime(doc["occurred_at"], _FMT)
                    docs.append(doc)
        return docs

    def log(self, operation, record_id, performed_by, details=None, entity=None):
        doc = {
            "operation": operation, "record_id": record_id, "entity": entity,
            "performed_by": performed_by, "occurred_at": utc_now().strftime(_FMT),
            "details": _clean(details or {}),
        }
        with open(self._path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(doc) + "\n")
        return "local"

    def find_by_record(self, record_id, entity=None):
        return [d for d in self._read()
                if d["record_id"] == record_id and (entity is None or d["entity"] == entity)]

    def find_by_date_range(self, start, end):
        return [d for d in self._read() if start <= d["occurred_at"] < end]

    def count_by_operation(self):
        counts = Counter(d["operation"] for d in self._read())
        return [{"operation": k, "count": v}
                for k, v in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))]

    def recent(self, limit=10):
        return list(reversed(self._read()))[:limit]

    def total(self):
        return len(self._read())
