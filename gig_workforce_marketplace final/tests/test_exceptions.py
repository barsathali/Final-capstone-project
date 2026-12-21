"""Unknown ids, invalid input and the menu never crashing."""
import pytest

from exception import (
    DuplicateReviewException, JobAlreadyFilledException, MarketplaceException,
    ProposalAlreadyAcceptedException, RecordNotFoundException, ValidationException,
)
from main.main_module import MainModule


@pytest.mark.parametrize("call", [
    lambda s: s.add_freelancer_skills(99, "Python"),
    lambda s: s.post_job(99, "T", "D", "100", "Python"),
    lambda s: s.submit_proposal(99, 1, "100"),
    lambda s: s.rank_proposals(99),
    lambda s: s.accept_proposal(99),
    lambda s: s.activate_contract(99),
    lambda s: s.record_payment(99),
    lambda s: s.add_review(99, 5, "x"),
])
def test_unknown_ids_raise_not_found(service, call):
    with pytest.raises(RecordNotFoundException):
        call(service)


def test_proposal_for_unknown_freelancer(service, world):
    with pytest.raises(RecordNotFoundException):
        service.submit_proposal(world["job"].job_id, 999, "100")


def test_negative_and_empty_input(service):
    with pytest.raises(ValidationException):
        service.register_client("  ", "x@example.com")
    with pytest.raises(ValidationException):
        service.register_freelancer("Ok", "not-an-email")
    with pytest.raises(ValidationException):
        service.register_freelancer("Ok", "ok@example.com", hourly_rate="-10")


def test_exception_hierarchy():
    assert issubclass(ProposalAlreadyAcceptedException, JobAlreadyFilledException)
    for exc in (ValidationException, RecordNotFoundException, DuplicateReviewException):
        assert issubclass(exc, MarketplaceException)


def _run_menu(service, answers, capsys):
    feed = iter(answers)

    def fake_input(_prompt):
        try:
            return next(feed)
        except StopIteration:
            raise EOFError from None

    MainModule(service, input_fn=fake_input).run()
    return capsys.readouterr().out


def test_menu_survives_invalid_input_and_exits(service, capsys):
    out = _run_menu(service, [
        "abc", "99", "",                       # invalid menu choices
        "1", "", "bad-email", "",              # client with missing name / bad email
        "6", "x", "y", "-5", "",               # proposal with garbage ids
        "8", "77", "78",                       # accept on a job that does not exist
        "9", "5", "7",                         # lifecycle with bad ids and action
        "0"], capsys)
    assert out.count("[ERROR]") >= 6
    assert "Goodbye" in out and "Traceback" not in out


def test_menu_happy_path_registers_client(service, capsys):
    out = _run_menu(service, ["1", "Neha", "neha@example.com", "LearnLoop", "0"], capsys)
    assert "Client registered with ID 1" in out


def test_menu_exits_cleanly_on_end_of_input(service, capsys):
    out = _run_menu(service, ["5"], capsys)  # EOF while answering a prompt
    assert "Traceback" not in out
