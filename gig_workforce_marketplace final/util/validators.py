"""Input validation helpers. Every function raises ValidationException on bad input."""
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from exception import ValidationException

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}$")
MAX_MONEY = Decimal("9999999999.99")
CENT = Decimal("0.01")


def require_text(value, field, max_len=100, required=True):
    text = " ".join(str(value).split()) if value is not None else ""
    if not text:
        if required:
            raise ValidationException(f"{field} is required.")
        return None
    if len(text) > max_len:
        raise ValidationException(f"{field} must be at most {max_len} characters.")
    return text


def validate_email(value):
    email = require_text(value, "Email", 150).lower()
    if not EMAIL_RE.match(email):
        raise ValidationException(f"'{email}' is not a valid email address.")
    return email


def validate_id(value, field):
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError):
        raise ValidationException(f"{field} must be a whole number.") from None
    if number <= 0:
        raise ValidationException(f"{field} must be a positive number.")
    return number


def validate_amount(value, field, required=True):
    if value is None or str(value).strip() == "":
        if required:
            raise ValidationException(f"{field} is required.")
        return None
    try:
        amount = Decimal(str(value).strip().replace(",", ""))
    except InvalidOperation:
        raise ValidationException(f"{field} must be a number.") from None
    if not amount.is_finite():
        raise ValidationException(f"{field} must be a number.")
    if amount <= 0:
        raise ValidationException(f"{field} must be greater than zero.")
    amount = amount.quantize(CENT, rounding=ROUND_HALF_UP)
    if amount > MAX_MONEY:
        raise ValidationException(f"{field} is too large.")
    return amount


def validate_rating(value):
    try:
        rating = int(str(value).strip())
    except (TypeError, ValueError):
        raise ValidationException("Rating must be a whole number from 1 to 5.") from None
    if not 1 <= rating <= 5:
        raise ValidationException("Rating must be between 1 and 5.")
    return rating


def parse_skill_list(raw, min_count=1):
    """Accept 'Python, SQL' or an iterable; trim, drop blanks and case-insensitive duplicates."""
    items = raw.split(",") if isinstance(raw, str) else list(raw or [])
    seen, result = set(), []
    for item in items:
        name = require_text(item, "Skill", 60, required=False)
        if name and name.lower() not in seen:
            seen.add(name.lower())
            result.append(name)
    if len(result) < min_count:
        raise ValidationException(f"Enter at least {min_count} skill(s), separated by commas.")
    return result


def parse_date(value, field="Date"):
    try:
        return datetime.strptime(str(value).strip(), "%Y-%m-%d")
    except ValueError:
        raise ValidationException(f"{field} must look like YYYY-MM-DD.") from None
