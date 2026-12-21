"""Scripted walkthrough of the whole journey (python -m main.main_module --demo).

Runs against whatever database is configured and uses unique demo e-mails, so it can be
repeated. Expected failures are shown on purpose to demonstrate the business rules.
"""
import time

from exception import MarketplaceException
from util import console


def _step(title):
    console.heading(title)


def _expect_failure(label, func, *args):
    try:
        func(*args)
    except MarketplaceException as exc:
        console.ok(f"{label} -> rejected as expected: {exc}")
    else:
        console.error(f"{label} -> should have been rejected!")


def run_demo(service):
    tag = str(int(time.time()))[-6:]

    _step("1. Register a client and three freelancers, assign skills")
    client = service.register_client("Demo Client", f"demo.client.{tag}@example.com", "Demo Co")
    console.ok(f"Client {client.client_id} registered")
    people = [("Asha Demo", "Python, SQL, AWS"), ("Ben Demo", "Python, SQL"), ("Chitra Demo", "Python")]
    freelancers = []
    for name, skills in people:
        f = service.register_freelancer(name, f"demo.{name.split()[0].lower()}.{tag}@example.com",
                                        "Demo freelancer", "1500")
        service.add_freelancer_skills(f.freelancer_id, skills)
        freelancers.append(f)
        console.ok(f"Freelancer {f.freelancer_id} {name}: {skills}")

    _step("2. Client posts a job with required skills")
    job = service.post_job(client.client_id, "Demo: orders API", "Python API with SQL storage on AWS.",
                           "90000", "Python, SQL, AWS")
    console.ok(f"Job {job.job_id} posted, requires {', '.join(job.skills)}")

    _step("3. Freelancers submit proposals (one each) - duplicate is rejected")
    amounts = ["85000", "80000", "70000"]
    proposals = []
    for f, amount in zip(freelancers, amounts):
        p = service.submit_proposal(job.job_id, f.freelancer_id, amount, "Happy to help.")
        proposals.append(p)
        console.ok(f"Proposal {p.proposal_id} from {f.name}: match {p.match_score}%")
    _expect_failure("Second proposal from the same freelancer (BR2)",
                    service.submit_proposal, job.job_id, freelancers[0].freelancer_id, "75000")

    _step("4. Rank proposals by skill match")
    console.print_table(service.rank_proposals(job.job_id), [
        ("Rank", "rank"), ("Proposal", "proposal_id"), ("Freelancer", "freelancer"),
        ("Match %", "match_score"), ("Amount", lambda r: console.money(r["amount"]))])

    _step("5. Accept the best proposal -> contract created, others rejected (BR1)")
    best = service.rank_proposals(job.job_id)[0]["proposal_id"]
    contract = service.accept_proposal(best)
    console.ok(f"Contract {contract.contract_id} created ({contract.status})")
    _expect_failure("Accepting the same proposal again", service.accept_proposal, best)
    _expect_failure("Accepting another proposal on the filled job",
                    service.accept_proposal, proposals[1].proposal_id)

    _step("6. Contract lifecycle, early review blocked (BR3), payment with commission (BR4)")
    _expect_failure("Review before completion", service.add_review, contract.contract_id, 5, "Great")
    _expect_failure("Payment before completion", service.record_payment, contract.contract_id)
    _expect_failure("Completing a contract that is not Active",
                    service.complete_contract, contract.contract_id)
    service.activate_contract(contract.contract_id)
    console.ok("Contract Offered -> Active")
    service.complete_contract(contract.contract_id)
    console.ok("Contract Active -> Completed")
    pay = service.record_payment(contract.contract_id)
    console.ok(f"Gross {console.money(pay['gross'])} | rate {pay['rate'] * 100:.2f}% | "
               f"commission {console.money(pay['commission'])} | net {console.money(pay['net'])}")
    review = service.add_review(contract.contract_id, 5, "Excellent work.")
    console.ok(f"Review {review.review_id} saved")
    _expect_failure("Second review on the same contract", service.add_review, contract.contract_id, 4)

    _step("7. Reports R1 - R3")
    console.print_table(service.report_top_freelancers(5), [
        ("#", "rank"), ("Freelancer", "name"), ("Paid", "paid_contracts"),
        ("Net earnings", lambda r: console.money(r["net_earnings"])),
        ("Avg rating", lambda r: r["avg_rating"] if r["avg_rating"] is not None else "unrated")])
    fill = service.report_job_fill_rate()
    console.info(f"Job fill rate: {fill['filled_jobs']}/{fill['eligible_jobs']} = {fill['fill_rate_pct']}%")
    console.print_table(service.report_skill_demand_supply()[:6], [
        ("Skill", "skill"), ("Jobs", "jobs_requesting"), ("Freelancers", "freelancers_offering"),
        ("Gap", "gap"), ("Market", "status")])

    _step("8. Activity log (MongoDB)")
    console.print_table(service.activity_counts(), [("Operation", "operation"), ("Count", "count")])
    console.print_table(service.find_activity_by_record(contract.contract_id, "Contract"), [
        ("Operation", "operation"), ("Record", "record_id"), ("By", "performed_by"), ("Details", "details")])
    for warning in service.pop_log_warnings():
        console.warn(warning)
    console.ok("Demo complete.")
