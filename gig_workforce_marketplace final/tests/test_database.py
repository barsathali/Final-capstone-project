"""Integration tests: constraints, transactions and connection handling."""
import pytest

from exception import DatabaseConnectionException


def test_foreign_key_prevents_orphan_job(ctx):
    _, db, _ = ctx
    with pytest.raises(db.integrity_errors):
        with db.transaction() as tx:
            tx.execute("INSERT INTO Job (client_id, title, description, budget, status, posted_at) "
                       "VALUES (999, 'x', 'y', 10, 'Open', '2026-01-01 00:00:00')")


def test_unique_constraint_on_proposal_job_freelancer(service, world, ctx):
    _, db, _ = ctx
    with pytest.raises(db.integrity_errors):
        with db.transaction() as tx:
            tx.execute("INSERT INTO Proposal (job_id, freelancer_id, amount, match_score, submitted_at) "
                       "VALUES (?, ?, 1, 0, '2026-01-01 00:00:00')",
                       (world["job"].job_id, world["freelancers"][0].freelancer_id))


def test_database_allows_only_one_accepted_proposal_per_job(service, world, ctx):
    _, db, _ = ctx
    service.accept_proposal(world["proposals"][0].proposal_id)
    with pytest.raises(db.integrity_errors):
        with db.transaction() as tx:
            tx.execute("UPDATE Proposal SET status = 'Accepted' WHERE proposal_id = ?",
                       (world["proposals"][1].proposal_id,))


def test_one_contract_per_proposal_and_one_review_per_contract(service, completed_contract, ctx):
    _, db, _ = ctx
    with pytest.raises(db.integrity_errors):
        with db.transaction() as tx:
            tx.execute("INSERT INTO Contract (proposal_id, agreed_amount, created_at) VALUES (?, 1, '2026-01-01 00:00:00')",
                       (completed_contract.proposal_id,))
    service.add_review(completed_contract.contract_id, 5, "ok")
    with pytest.raises(db.integrity_errors):
        with db.transaction() as tx:
            tx.execute("INSERT INTO Review (contract_id, rating, created_at) VALUES (?, 5, '2026-01-01 00:00:00')",
                       (completed_contract.contract_id,))


def test_check_constraints_block_bad_money_and_rating(service, completed_contract, ctx):
    _, db, _ = ctx
    with pytest.raises(db.integrity_errors):
        with db.transaction() as tx:
            tx.execute("INSERT INTO Review (contract_id, rating, created_at) VALUES (?, 9, '2026-01-01 00:00:00')",
                       (completed_contract.contract_id,))
    with pytest.raises(db.integrity_errors):
        with db.transaction() as tx:
            tx.execute("UPDATE Contract SET agreed_amount = -1")


def test_transaction_rolls_back_every_statement_on_error(ctx):
    _, db, _ = ctx
    with pytest.raises(RuntimeError):
        with db.transaction() as tx:
            tx.execute("INSERT INTO Client (name, email, created_at) VALUES ('A', 'a@x.com', '2026-01-01 00:00:00')")
            tx.execute("INSERT INTO Client (name, email, created_at) VALUES ('B', 'b@x.com', '2026-01-01 00:00:00')")
            raise RuntimeError("boom")
    assert db.fetch_one("SELECT COUNT(*) FROM Client")[0] == 0


def test_commit_persists(ctx):
    _, db, _ = ctx
    with db.transaction() as tx:
        tx.execute("INSERT INTO Client (name, email, created_at) VALUES ('A', 'a@x.com', '2026-01-01 00:00:00')")
    assert db.fetch_one("SELECT COUNT(*) FROM Client")[0] == 1


def test_connection_closes(tmp_path):
    from util.db_connection import Database
    from util.db_setup import run_setup
    from util.property_reader import Settings
    s = Settings(backend="sqlite", sqlite_path=str(tmp_path / "c.db"))
    run_setup(s)
    db = Database(s).connect()
    db.close()
    with pytest.raises(DatabaseConnectionException):
        db.fetch_one("SELECT 1")


def test_seed_meets_minimums_and_scores_are_consistent(seeded):
    service, db, _ = seeded
    for table in ("Client", "Freelancer", "Skill"):
        assert db.fetch_one(f"SELECT COUNT(*) FROM {table}")[0] >= 5
    assert db.fetch_one("SELECT COUNT(*) FROM Proposal")[0] >= 15
    from util import calculations as calc
    rows = db.fetch_all("SELECT job_id, freelancer_id, match_score FROM Proposal")
    for job_id, freelancer_id, stored in rows:
        req = [r[0] for r in db.fetch_all(
            "SELECT s.name FROM JobSkill j JOIN Skill s ON s.skill_id = j.skill_id WHERE j.job_id = ?", (job_id,))]
        have = [r[0] for r in db.fetch_all(
            "SELECT s.name FROM FreelancerSkill f JOIN Skill s ON s.skill_id = f.skill_id WHERE f.freelancer_id = ?", (freelancer_id,))]
        assert calc.match_score(req, have) == calc.to_money(stored)


def test_seed_commission_matches_tier_rules(seeded):
    _, db, _ = seeded
    for gross, rate, commission, net in db.fetch_all(
            "SELECT agreed_amount, commission_rate, commission_amount, net_amount "
            "FROM Contract WHERE payment_status = 'Paid'"):
        assert float(commission) + float(net) == float(gross)
        assert abs(float(gross) * float(rate) - float(commission)) < 0.01
