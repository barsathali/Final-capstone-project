from decimal import Decimal

import pytest

from exception import ValidationException
from util import validators as v


@pytest.mark.parametrize("bad", ["", "   ", None, "no-at-sign", "a@b", "a b@c.com", "@x.com"])
def test_invalid_emails(bad):
    with pytest.raises(ValidationException):
        v.validate_email(bad)


def test_email_is_normalised():
    assert v.validate_email("  Priya@Example.COM ") == "priya@example.com"


def test_empty_name_rejected():
    with pytest.raises(ValidationException):
        v.require_text("   ", "Name")


@pytest.mark.parametrize("bad", ["0", "6", "-1", "abc", "", None, "4.5"])
def test_invalid_rating(bad):
    with pytest.raises(ValidationException):
        v.validate_rating(bad)


@pytest.mark.parametrize("bad", ["-5", "0", "abc", "", "NaN", "Infinity", "99999999999999"])
def test_invalid_amounts(bad):
    with pytest.raises(ValidationException):
        v.validate_amount(bad, "Amount")


def test_amount_is_decimal_and_rounded():
    assert v.validate_amount("1,250.456", "Amount") == Decimal("1250.46")


def test_optional_amount_may_be_blank():
    assert v.validate_amount("", "Rate", required=False) is None


@pytest.mark.parametrize("bad", ["0", "-3", "x", "", None])
def test_invalid_ids(bad):
    with pytest.raises(ValidationException):
        v.validate_id(bad, "ID")


def test_skill_list_dedupes_case_insensitively():
    assert v.parse_skill_list("Python, python, SQL ,, ") == ["Python", "SQL"]


def test_skill_list_requires_one():
    with pytest.raises(ValidationException):
        v.parse_skill_list(" , ,")


def test_bad_date_rejected():
    with pytest.raises(ValidationException):
        v.parse_date("31/12/2026")
