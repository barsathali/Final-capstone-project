"""Activity log: local-file fallback, MongoDB code path (via mongomock) and service wiring."""
from datetime import datetime, timedelta, timezone

import pytest

from dao.activity_log_dao import ActivityLogDao
from dao.local_activity_log import LocalFileActivityLog


def _exercise(log):
    log.log("PROPOSAL_SUBMITTED", 104, "freelancer:12", {"job_id": 21, "match_score": 80.0}, "Proposal")
    log.log("PROPOSAL_SUBMITTED", 105, "freelancer:13", {"job_id": 21}, "Proposal")
    log.log("JOB_POSTED", 104, "client:1", {"title": "x"}, "Job")
    assert [d["operation"] for d in log.find_by_record(104)] == ["PROPOSAL_SUBMITTED", "JOB_POSTED"]
    assert len(log.find_by_record(104, entity="Job")) == 1
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    assert len(log.find_by_date_range(now - timedelta(minutes=5), now + timedelta(minutes=5))) == 3
    assert log.find_by_date_range(now - timedelta(days=3), now - timedelta(days=2)) == []
    counts = {c["operation"]: c["count"] for c in log.count_by_operation()}
    assert counts == {"PROPOSAL_SUBMITTED": 2, "JOB_POSTED": 1}
    assert log.total() == 3 and len(log.recent(2)) == 2


def test_local_file_log(tmp_path):
    _exercise(LocalFileActivityLog(str(tmp_path / "a.jsonl")))


def test_mongodb_dao_with_mongomock():
    mongomock = pytest.importorskip("mongomock")
    dao = ActivityLogDao(mongomock.MongoClient().db.activity_log)
    dao.ensure_indexes()
    _exercise(dao)


def test_decimal_values_are_stored_as_strings():
    mongomock = pytest.importorskip("mongomock")
    from decimal import Decimal
    dao = ActivityLogDao(mongomock.MongoClient().db.activity_log)
    dao.log("PAYMENT_RECORDED", 1, "x", {"net": Decimal("68000.00")}, "Contract")
    assert dao.find_by_record(1)[0]["details"]["net"] == "68000.00"


def test_every_successful_operation_writes_one_log_entry(service, ctx, world):
    _, _, activity = ctx
    # world: 1 client + 3 freelancers + 3 skill assignments + 1 job + 3 proposals = 11
    assert activity.total() == 11
    c = service.accept_proposal(world["proposals"][0].proposal_id)
    assert activity.total() == 12
    assert activity.find_by_record(c.contract_id, "Contract") == []  # acceptance is logged on the proposal
    assert len(activity.find_by_record(world["proposals"][0].proposal_id, "Proposal")) == 2


def test_failed_operations_are_not_logged(service, ctx):
    _, _, activity = ctx
    with pytest.raises(Exception):
        service.register_client("", "bad")
    assert activity.total() == 0


def test_service_find_activity_between_dates(service, ctx):
    service.register_client("A", "a@example.com")
    today = datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d")
    assert len(service.find_activity_between(today, today)) == 1


def test_logging_failure_never_undoes_sql_commit(service, ctx, monkeypatch):
    _, db, activity = ctx

    def broken(*args, **kwargs):
        raise ConnectionError("mongo down")

    monkeypatch.setattr(activity, "log", broken)
    client = service.register_client("Resilient", "r@example.com")
    assert db.fetch_one("SELECT COUNT(*) FROM Client WHERE client_id = ?", (client.client_id,))[0] == 1
    warnings = service.pop_log_warnings()
    assert len(warnings) == 1 and "mongo down" in warnings[0]
    assert service.pop_log_warnings() == []
