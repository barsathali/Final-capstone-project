"""Shared fixtures. Tests run on a throw-away SQLite database and a local-file activity log,
so they are repeatable, order-independent and need no servers."""
import pytest

from dao.local_activity_log import LocalFileActivityLog
from dao.marketplace_service_impl import MarketplaceServiceImpl
from util.db_connection import Database
from util.db_setup import run_setup
from util.property_reader import DEFAULT_TIERS, Settings


def _build(tmp_path, seed):
    settings = Settings(backend="sqlite", sqlite_path=str(tmp_path / "test.db"),
                        activity_fallback_path=str(tmp_path / "activity.jsonl"))
    run_setup(settings, seed=seed)
    db = Database(settings).connect()
    activity = LocalFileActivityLog(settings.activity_fallback_path)
    return MarketplaceServiceImpl(db, activity, DEFAULT_TIERS), db, activity


@pytest.fixture
def ctx(tmp_path):
    """Empty schema (no seed rows)."""
    service, db, activity = _build(tmp_path, seed=False)
    yield service, db, activity
    db.close()


@pytest.fixture
def service(ctx):
    return ctx[0]


@pytest.fixture
def seeded(tmp_path):
    service, db, activity = _build(tmp_path, seed=True)
    yield service, db, activity
    db.close()


@pytest.fixture
def world(service):
    """One client, three freelancers, one job needing Python+SQL+AWS, three proposals."""
    client = service.register_client("Acme Corp", "acme@example.com", "Acme")
    people = []
    for name, skills in [("Asha", "Python, SQL, AWS"), ("Ben", "Python, SQL"), ("Chitra", "Python")]:
        f = service.register_freelancer(name, f"{name.lower()}@example.com")
        service.add_freelancer_skills(f.freelancer_id, skills)
        people.append(f)
    job = service.post_job(client.client_id, "Orders API", "Build it", "90000", "Python, SQL, AWS")
    props = [service.submit_proposal(job.job_id, f.freelancer_id, amt)
             for f, amt in zip(people, ["85000", "80000", "70000"])]
    return {"client": client, "freelancers": people, "job": job, "proposals": props}


@pytest.fixture
def completed_contract(service, world):
    contract = service.accept_proposal(world["proposals"][0].proposal_id)
    service.activate_contract(contract.contract_id)
    service.complete_contract(contract.contract_id)
    return contract
