"""BR1-BR4 and the FR1-FR5 workflows against a real (SQLite) database."""
from decimal import Decimal

import pytest

from exception import (
    DuplicatePaymentException, DuplicateProposalException, DuplicateRecordException,
    DuplicateReviewException, InvalidContractTransitionException, JobNotOpenException,
    PaymentNotAllowedException, ProposalAlreadyAcceptedException, ReviewNotAllowedException,
    ValidationException,
)


# ---------------------------------------------------------------- FR1 / FR2
def test_register_client_and_duplicate_email(service):
    c = service.register_client("Neha", "neha@example.com", "LearnLoop")
    assert c.client_id == 1
    with pytest.raises(DuplicateRecordException):
        service.register_client("Neha 2", "NEHA@example.com")


def test_skills_are_shared_and_case_insensitive(service):
    f = service.register_freelancer("Ravi", "ravi@example.com")
    first = service.add_freelancer_skills(f.freelancer_id, "Python, SQL")
    again = service.add_freelancer_skills(f.freelancer_id, "python")
    assert first["added"] == ["Python", "SQL"]
    assert again["added"] == []  # already had it


def test_post_job_requires_skills_and_positive_budget(service):
    c = service.register_client("A", "a@example.com")
    with pytest.raises(ValidationException):
        service.post_job(c.client_id, "T", "D", "1000", " , ")
    with pytest.raises(ValidationException):
        service.post_job(c.client_id, "T", "D", "-5", "Python")


def test_browse_filters_by_keyword_and_skill(service, world):
    assert len(service.browse_jobs()) == 1
    assert len(service.browse_jobs(keyword="orders")) == 1
    assert service.browse_jobs(keyword="zzz") == []
    assert len(service.browse_jobs(skill="aws")) == 1
    assert service.browse_jobs(skill="Java") == []


# ---------------------------------------------------------------- BR2 / FR3
def test_br2_first_proposal_succeeds_with_score(world):
    scores = [p.match_score for p in world["proposals"]]
    assert scores == [Decimal("100.00"), Decimal("66.67"), Decimal("33.33")]


def test_br2_duplicate_proposal_rejected(service, world):
    with pytest.raises(DuplicateProposalException):
        service.submit_proposal(world["job"].job_id, world["freelancers"][0].freelancer_id, "1000")


def test_br2_same_freelancer_can_bid_on_another_job(service, world):
    job2 = service.post_job(world["client"].client_id, "Second", "Desc", "5000", "Python")
    p = service.submit_proposal(job2.job_id, world["freelancers"][0].freelancer_id, "4000")
    assert p.match_score == Decimal("100.00")


def test_proposal_on_unopen_job_rejected(service, world):
    service.accept_proposal(world["proposals"][0].proposal_id)
    extra = service.register_freelancer("Late", "late@example.com")
    with pytest.raises(JobNotOpenException):
        service.submit_proposal(world["job"].job_id, extra.freelancer_id, "1000")


def test_ranking_orders_by_score_then_rating_then_time(service, world):
    ranked = service.rank_proposals(world["job"].job_id)
    assert [r["freelancer"] for r in ranked] == ["Asha", "Ben", "Chitra"]
    assert [r["rank"] for r in ranked] == [1, 2, 3]


def test_ranking_tie_break_is_deterministic(service):
    c = service.register_client("A", "a@example.com")
    job = service.post_job(c.client_id, "T", "D", "1000", "Python")
    ids = []
    for n in ("one", "two"):
        f = service.register_freelancer(n, f"{n}@example.com")
        service.add_freelancer_skills(f.freelancer_id, "Python")
        ids.append(service.submit_proposal(job.job_id, f.freelancer_id, "900").proposal_id)
    ranked = service.rank_proposals(job.job_id)
    assert [r["proposal_id"] for r in ranked] == sorted(ids)


# ---------------------------------------------------------------- BR1 / FR4
def test_br1_accept_creates_contract_and_rejects_others(service, world, ctx):
    _, db, _ = ctx
    contract = service.accept_proposal(world["proposals"][0].proposal_id)
    assert contract.status == "Offered" and contract.agreed_amount == Decimal("85000.00")
    statuses = [r[0] for r in db.fetch_all(
        "SELECT status FROM Proposal ORDER BY proposal_id")]
    assert statuses == ["Accepted", "Rejected", "Rejected"]
    assert db.fetch_one("SELECT status FROM Job")[0] == "Filled"


def test_br1_second_acceptance_fails(service, world):
    service.accept_proposal(world["proposals"][0].proposal_id)
    with pytest.raises(ProposalAlreadyAcceptedException):
        service.accept_proposal(world["proposals"][0].proposal_id)
    with pytest.raises(ValidationException):  # a rejected proposal cannot be accepted
        service.accept_proposal(world["proposals"][1].proposal_id)


def test_br1_failed_acceptance_changes_nothing(service, world, ctx):
    _, db, _ = ctx
    with pytest.raises(ValidationException):
        service.accept_proposal("abc")
    assert db.fetch_one("SELECT COUNT(*) FROM Contract")[0] == 0
    assert db.fetch_one("SELECT COUNT(*) FROM Proposal WHERE status = 'Pending'")[0] == 3


def test_contract_lifecycle_happy_path(service, world):
    c = service.accept_proposal(world["proposals"][0].proposal_id)
    assert service.activate_contract(c.contract_id)["to"] == "Active"
    assert service.complete_contract(c.contract_id)["to"] == "Completed"


def test_invalid_transition_raises(service, world):
    c = service.accept_proposal(world["proposals"][0].proposal_id)
    with pytest.raises(InvalidContractTransitionException):
        service.complete_contract(c.contract_id)


def test_cancelled_contract_closes_job_and_is_terminal(service, world, ctx):
    _, db, _ = ctx
    c = service.accept_proposal(world["proposals"][0].proposal_id)
    service.cancel_contract(c.contract_id)
    assert db.fetch_one("SELECT status FROM Job")[0] == "Closed"
    with pytest.raises(InvalidContractTransitionException):
        service.activate_contract(c.contract_id)


# ---------------------------------------------------------------- BR4 payment
def test_payment_requires_completed_contract(service, world):
    c = service.accept_proposal(world["proposals"][0].proposal_id)
    with pytest.raises(PaymentNotAllowedException):
        service.record_payment(c.contract_id)


def test_br4_first_payment_uses_lowest_tier(service, completed_contract):
    pay = service.record_payment(completed_contract.contract_id)
    assert pay["rate"] == Decimal("0.20")
    assert pay["commission"] == Decimal("17000.00") and pay["net"] == Decimal("68000.00")
    assert pay["lifetime_before"] == Decimal("0.00")


def test_payment_cannot_be_recorded_twice(service, completed_contract):
    service.record_payment(completed_contract.contract_id)
    with pytest.raises(DuplicatePaymentException):
        service.record_payment(completed_contract.contract_id)


def test_br4_tier_improves_with_lifetime_earnings(service, world, completed_contract):
    service.record_payment(completed_contract.contract_id)          # lifetime now 85,000
    job2 = service.post_job(world["client"].client_id, "Big job", "Desc", "200000", "Python")
    f = world["freelancers"][0]
    p = service.submit_proposal(job2.job_id, f.freelancer_id, "100000")
    c2 = service.accept_proposal(p.proposal_id)
    service.activate_contract(c2.contract_id)
    service.complete_contract(c2.contract_id)
    second = service.record_payment(c2.contract_id)                 # lifetime before = 85,000 -> 20%
    assert second["rate"] == Decimal("0.20")
    job3 = service.post_job(world["client"].client_id, "Third", "Desc", "50000", "Python")
    p3 = service.submit_proposal(job3.job_id, f.freelancer_id, "40000")
    c3 = service.accept_proposal(p3.proposal_id)
    service.activate_contract(c3.contract_id)
    service.complete_contract(c3.contract_id)
    third = service.record_payment(c3.contract_id)                  # lifetime before = 185,000 -> 15%
    assert third["rate"] == Decimal("0.15")
    assert third["commission"] == Decimal("6000.00")


# ---------------------------------------------------------------- BR3 / FR5
def test_br3_review_before_completion_rejected(service, world):
    c = service.accept_proposal(world["proposals"][0].proposal_id)
    with pytest.raises(ReviewNotAllowedException):
        service.add_review(c.contract_id, 5, "Too early")


def test_br3_review_after_completion_then_duplicate_rejected(service, completed_contract):
    review = service.add_review(completed_contract.contract_id, 4, "Good")
    assert review.rating == 4
    with pytest.raises(DuplicateReviewException):
        service.add_review(completed_contract.contract_id, 5, "Again")


def test_review_rating_is_validated(service, completed_contract):
    with pytest.raises(ValidationException):
        service.add_review(completed_contract.contract_id, 9, "Bad rating")
