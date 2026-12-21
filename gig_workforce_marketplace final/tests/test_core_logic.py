"""Pure calculations: skill match, commission tiers, rounding, lifecycle rules."""
from decimal import Decimal

import pytest

from exception import InvalidContractTransitionException, ValidationException
from util import calculations as calc
from util.property_reader import DEFAULT_TIERS


def test_match_score_exact():
    assert calc.match_score(["Python", "SQL"], ["sql", "python", "aws"]) == Decimal("100.00")


def test_match_score_partial_rounds_two_decimals():
    assert calc.match_score(["Python", "SQL", "AWS"], ["Python"]) == Decimal("33.33")
    assert calc.match_score(["Python", "SQL", "AWS"], ["Python", "SQL"]) == Decimal("66.67")


def test_match_score_zero_overlap():
    assert calc.match_score(["Java"], ["Python"]) == Decimal("0.00")


def test_match_score_ignores_case_and_duplicates():
    assert calc.match_score(["Python", "python "], ["PYTHON"]) == Decimal("100.00")


def test_match_score_requires_at_least_one_skill():
    with pytest.raises(ValidationException):
        calc.match_score([], ["Python"])


@pytest.mark.parametrize("earnings, rate", [
    ("0", "0.20"), ("99999.99", "0.20"), ("100000", "0.15"),
    ("249999.99", "0.15"), ("250000", "0.10"), ("9000000", "0.10"),
])
def test_commission_tier_boundaries(earnings, rate):
    assert calc.commission_rate_for(Decimal(earnings), DEFAULT_TIERS) == Decimal(rate)


def test_commission_and_net_add_up_to_gross():
    commission, net = calc.calculate_commission(Decimal("85000"), Decimal("0.20"))
    assert (commission, net) == (Decimal("17000.00"), Decimal("68000.00"))
    assert commission + net == Decimal("85000.00")


def test_commission_uses_decimal_half_up_rounding():
    # 0.15 * 33.33 = 4.9995 -> 5.00 (float arithmetic would give 4.9994999...)
    commission, net = calc.calculate_commission(Decimal("33.33"), Decimal("0.15"))
    assert commission == Decimal("5.00") and net == Decimal("28.33")


def test_to_money_half_up():
    assert calc.to_money("2.675") == Decimal("2.68")


@pytest.mark.parametrize("current, target", [
    ("Offered", "Active"), ("Offered", "Cancelled"), ("Active", "Completed"), ("Active", "Cancelled"),
])
def test_valid_transitions(current, target):
    calc.ensure_transition(current, target)


@pytest.mark.parametrize("current, target", [
    ("Offered", "Completed"), ("Completed", "Active"), ("Completed", "Cancelled"),
    ("Cancelled", "Active"), ("Active", "Offered"),
])
def test_invalid_transitions(current, target):
    with pytest.raises(InvalidContractTransitionException):
        calc.ensure_transition(current, target)
