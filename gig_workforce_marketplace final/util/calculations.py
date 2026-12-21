"""Pure business calculations (no database): skill match, commission, lifecycle."""
from decimal import Decimal, ROUND_HALF_UP

from exception import InvalidContractTransitionException, ValidationException

CENT = Decimal("0.01")

# Contract lifecycle: Offered -> Active -> Completed, Offered/Active -> Cancelled.
ALLOWED_TRANSITIONS = {
    "Offered": {"Active", "Cancelled"},
    "Active": {"Completed", "Cancelled"},
    "Completed": set(),
    "Cancelled": set(),
}


def to_money(value):
    """Convert anything numeric to Decimal rounded to 0.01 (ROUND_HALF_UP)."""
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def match_score(required_skills, freelancer_skills):
    """(required skills the freelancer has / required skills) x 100, two decimals."""
    required = {s.strip().lower() for s in required_skills if s and s.strip()}
    if not required:
        raise ValidationException("A job must have at least one required skill.")
    have = {s.strip().lower() for s in freelancer_skills if s and s.strip()}
    score = Decimal(len(required & have)) * 100 / Decimal(len(required))
    return score.quantize(CENT, rounding=ROUND_HALF_UP)


def commission_rate_for(lifetime_earnings, tiers):
    """Rate of the highest tier whose threshold is <= lifetime earnings (lower bound inclusive)."""
    earnings = Decimal(str(lifetime_earnings))
    rate = None
    for threshold, tier_rate in sorted(tiers):
        if earnings >= threshold:
            rate = tier_rate
    if rate is None:
        raise ValidationException("No commission tier covers these earnings.")
    return rate


def calculate_commission(gross_amount, rate):
    """Return (commission, freelancer_net); commission rounded half-up to 0.01."""
    gross = to_money(gross_amount)
    commission = to_money(gross * Decimal(str(rate)))
    return commission, gross - commission


def ensure_transition(current, target):
    if target not in ALLOWED_TRANSITIONS.get(current, set()):
        raise InvalidContractTransitionException(
            f"A contract cannot move from {current} to {target}."
        )
