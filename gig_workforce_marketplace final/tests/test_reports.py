"""R1-R3 against the seed data (expected numbers worked out by hand from 02_seed_data.sql)."""
from decimal import Decimal


def test_r1_ranks_by_net_earnings_then_rating(seeded):
    service, _, _ = seeded
    rows = service.report_top_freelancers()
    assert [r["name"] for r in rows[:2]] == ["Vikram Singh", "Ananya Rao"]
    assert rows[0]["net_earnings"] == Decimal("80000.00") and rows[0]["avg_rating"] == Decimal("4.00")
    assert rows[1]["net_earnings"] == Decimal("56000.00")
    assert len(rows) == 8  # every freelancer appears, even with no earnings


def test_r1_unpaid_and_unrated_freelancers_listed_with_zero(seeded):
    service, _, _ = seeded
    imran = next(r for r in service.report_top_freelancers() if r["name"] == "Imran Sheikh")
    assert imran["net_earnings"] == Decimal("0.00") and imran["avg_rating"] is None


def test_r1_limit(seeded):
    assert len(seeded[0].report_top_freelancers(limit=3)) == 3


def test_r2_fill_rate_numerator_denominator_percentage(seeded):
    r = seeded[0].report_job_fill_rate()
    assert (r["filled_jobs"], r["eligible_jobs"], r["open_jobs"]) == (5, 9, 4)
    assert r["fill_rate_pct"] == Decimal("55.56")


def test_r2_with_no_jobs_is_zero_not_an_error(service):
    r = service.report_job_fill_rate()
    assert r["eligible_jobs"] == 0 and r["fill_rate_pct"] == Decimal("0.00")


def test_r3_demand_and_supply_counts(seeded):
    rows = {r["skill"]: r for r in seeded[0].report_skill_demand_supply()}
    assert rows["Python"]["jobs_requesting"] == 4 and rows["Python"]["freelancers_offering"] == 4
    assert rows["SQL"]["jobs_requesting"] == 5 and rows["SQL"]["freelancers_offering"] == 3
    assert rows["SQL"]["status"] == "Shortage"
    assert len(rows) == 12


def test_r3_includes_skills_with_supply_but_no_demand(service):
    f = service.register_freelancer("Solo", "solo@example.com")
    service.add_freelancer_skills(f.freelancer_id, "Rust")
    row = service.report_skill_demand_supply()[0]
    assert (row["skill"], row["jobs_requesting"], row["freelancers_offering"]) == ("Rust", 0, 1)
    assert row["status"] == "Surplus"
