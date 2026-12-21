"""Menu-driven console application. Input/output only: every action calls the service."""
import argparse
import logging
import os
import sys

from dao.marketplace_service_impl import MarketplaceServiceImpl
from exception import DatabaseConnectionException, MarketplaceException, ValidationException
from util import console
from util.db_connection import Database
from util.mongo_connection import create_activity_log
from util.property_reader import Settings
from util.validators import parse_date

MENU = """
======================================================================
   GIG WORKFORCE & FREELANCE TALENT MARKETPLACE
======================================================================
   1. Register client
   2. Register freelancer
   3. Add / assign freelancer skills
   4. Post job and required skills
   5. Browse jobs
   6. Submit proposal
   7. Rank proposals by skill match
   8. Accept proposal / create contract
   9. Activate or complete contract
  10. Record payment and calculate commission
  11. Add contract review
  12. Report R1 - Top freelancers
  13. Report R2 - Job fill rate
  14. Report R3 - Skill demand vs supply
  15. View activity log / operation counts
   0. Exit
----------------------------------------------------------------------"""


class MainModule:
    def __init__(self, service, input_fn=input):
        self.service = service
        self._input = input_fn
        self._handlers = {
            "1": self.register_client, "2": self.register_freelancer, "3": self.add_skills,
            "4": self.post_job, "5": self.browse_jobs, "6": self.submit_proposal,
            "7": self.rank_proposals, "8": self.accept_proposal, "9": self.contract_lifecycle,
            "10": self.record_payment, "11": self.add_review, "12": self.report_r1,
            "13": self.report_r2, "14": self.report_r3, "15": self.activity_log,
        }

    # ---------------------------------------------------------------- loop
    def run(self):
        while True:
            print(MENU)
            try:
                choice = self._ask("Enter choice").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if choice == "0":
                print("Goodbye!")
                break
            handler = self._handlers.get(choice)
            if handler is None:
                console.error("Invalid choice. Please enter a number from 0 to 15.")
                continue
            try:
                handler()
            except MarketplaceException as exc:
                console.error(str(exc))
            except EOFError:
                break
            except KeyboardInterrupt:
                print()
                console.warn("Cancelled.")
            except Exception as exc:  # noqa: BLE001 - the menu must never crash
                logging.getLogger("marketplace").exception("Unexpected error")
                console.error(f"Unexpected error ({type(exc).__name__}): {exc}")
            for warning in self.service.pop_log_warnings():
                console.warn(warning + " (the database change itself was saved)")

    def _ask(self, label):
        return self._input(f"{label}: ")

    # ---------------------------------------------------------------- FR1
    def register_client(self):
        client = self.service.register_client(
            self._ask("Client name"), self._ask("Email"), self._ask("Company (optional)"))
        console.ok(f"Client registered with ID {client.client_id}.")

    def register_freelancer(self):
        f = self.service.register_freelancer(
            self._ask("Freelancer name"), self._ask("Email"),
            self._ask("Headline (optional)"), self._ask("Hourly rate (optional)"))
        console.ok(f"Freelancer registered with ID {f.freelancer_id}.")

    def add_skills(self):
        self._show_freelancers()
        fid = self._ask("Freelancer ID")
        result = self.service.add_freelancer_skills(fid, self._ask("Skills (comma separated)"))
        console.ok(f"Added: {', '.join(result['added']) or 'nothing new'}")
        console.info(f"Skills now: {', '.join(result['all_skills'])}")

    # ---------------------------------------------------------------- FR2
    def post_job(self):
        console.print_table(self.service.list_clients(), [
            ("ID", "client_id"), ("Name", "name"), ("Company", "company")])
        job = self.service.post_job(
            self._ask("Client ID"), self._ask("Job title"), self._ask("Description"),
            self._ask("Budget (INR)"), self._ask("Required skills (comma separated)"))
        console.ok(f"Job {job.job_id} posted with skills: {', '.join(job.skills)}.")

    def browse_jobs(self):
        keyword = self._ask("Keyword filter (Enter to skip)")
        skill = self._ask("Skill filter (Enter to skip)")
        status = self._ask("Status Open/Filled/Closed/All [Open]").strip().title() or "Open"
        jobs = self.service.browse_jobs(keyword or None, skill or None, status)
        console.print_table(jobs, [
            ("ID", "job_id"), ("Title", "title"), ("Client", "client"),
            ("Budget", lambda j: console.money(j["budget"])), ("Status", "status"),
            ("Skills", "skills"), ("Props", "proposals")], empty="No jobs match.")

    # ---------------------------------------------------------------- FR3
    def submit_proposal(self):
        self._show_freelancers()
        p = self.service.submit_proposal(
            self._ask("Job ID"), self._ask("Freelancer ID"),
            self._ask("Proposed amount (INR)"), self._ask("Cover note (optional)"))
        console.ok(f"Proposal {p.proposal_id} submitted. Skill match: {p.match_score}%.")

    def _print_ranking(self, ranked):
        console.print_table(ranked, [
            ("Rank", "rank"), ("Proposal", "proposal_id"), ("Freelancer", "freelancer"),
            ("Match %", "match_score"),
            ("Skills matched", lambda r: f"{len(r['matched'])}/{r['required']}"),
            ("Amount", lambda r: console.money(r["amount"])),
            ("Rating", lambda r: r["avg_rating"] if r["avg_rating"] is not None else "unrated"),
            ("Status", "status")], empty="No proposals for this job yet.")

    def rank_proposals(self):
        self._print_ranking(self.service.rank_proposals(self._ask("Job ID")))
        console.info("Match % = required skills the freelancer has / required skills x 100. "
                     "Ties: higher rating, then earlier proposal.")

    # ---------------------------------------------------------------- FR4
    def accept_proposal(self):
        job_id = self._ask("Job ID")
        self._print_ranking(self.service.rank_proposals(job_id))
        contract = self.service.accept_proposal(self._ask("Proposal ID to accept"))
        console.ok(f"Contract {contract.contract_id} created (status {contract.status}, "
                   f"{console.money(contract.agreed_amount)}). Other proposals were rejected.")

    def contract_lifecycle(self):
        console.print_table(self.service.list_contracts(), [
            ("ID", "contract_id"), ("Job", "job"), ("Freelancer", "freelancer"),
            ("Amount", lambda c: console.money(c["amount"])), ("Status", "status"),
            ("Payment", "payment")], empty="No contracts yet.")
        cid = self._ask("Contract ID")
        action = self._ask("1 = Activate, 2 = Complete, 3 = Cancel").strip()
        actions = {"1": self.service.activate_contract, "2": self.service.complete_contract,
                   "3": self.service.cancel_contract}
        if action not in actions:
            raise ValidationException("Choose 1, 2 or 3.")
        result = actions[action](cid)
        console.ok(f"Contract {result['contract_id']}: {result['from']} -> {result['to']}.")

    def record_payment(self):
        p = self.service.record_payment(self._ask("Contract ID"))
        console.ok(f"Payment recorded for contract {p['contract_id']}.")
        print(f"   Gross amount        : {console.money(p['gross'])}")
        print(f"   Lifetime earnings   : {console.money(p['lifetime_before'])} (before this payment)")
        print(f"   Commission rate     : {p['rate'] * 100:.2f}%")
        print(f"   Platform commission : {console.money(p['commission'])}")
        print(f"   Freelancer net      : {console.money(p['net'])}")

    # ---------------------------------------------------------------- FR5
    def add_review(self):
        review = self.service.add_review(
            self._ask("Contract ID"), self._ask("Rating (1-5)"), self._ask("Comment (optional)"))
        console.ok(f"Review {review.review_id} saved ({review.rating}/5).")

    # ---------------------------------------------------------------- reports
    def report_r1(self):
        console.heading("R1 - Top freelancers (by net paid earnings, then rating)")
        console.print_table(self.service.report_top_freelancers(), [
            ("#", "rank"), ("Freelancer", "name"), ("Paid contracts", "paid_contracts"),
            ("Gross", lambda r: console.money(r["gross_earnings"])),
            ("Net earnings", lambda r: console.money(r["net_earnings"])),
            ("Avg rating", lambda r: r["avg_rating"] if r["avg_rating"] is not None else "unrated"),
            ("Reviews", "review_count")])
        console.info("Only Paid contracts count as earnings. Unrated freelancers are listed after rated ones.")

    def report_r2(self):
        r = self.service.report_job_fill_rate()
        console.heading("R2 - Job fill rate")
        print(f"   Filled jobs        : {r['filled_jobs']}")
        print(f"   Eligible jobs      : {r['eligible_jobs']}  (Open {r['open_jobs']} + Filled {r['filled_jobs']})")
        print(f"   Fill rate          : {r['fill_rate_pct']}%")
        console.info("Eligible = Open + Filled. Closed (cancelled) jobs are excluded.")

    def report_r3(self):
        console.heading("R3 - Skill demand vs supply")
        console.print_table(self.service.report_skill_demand_supply(), [
            ("Skill", "skill"), ("Jobs requesting", "jobs_requesting"),
            ("Freelancers offering", "freelancers_offering"), ("Gap", "gap"), ("Market", "status")])

    # ---------------------------------------------------------------- activity log
    def activity_log(self):
        choice = self._ask("1 = Latest entries, 2 = Find by record ID, 3 = Date range, "
                           "4 = Counts by operation [1]").strip() or "1"
        columns = [("When (UTC)", "occurred_at"), ("Operation", "operation"), ("Entity", "entity"),
                   ("Record", "record_id"), ("By", "performed_by"), ("Details", "details")]
        if choice == "1":
            entries = self.service.recent_activity(10)
        elif choice == "2":
            entries = self.service.find_activity_by_record(
                self._ask("Record ID"), self._ask("Entity (Client/Job/Proposal/Contract..., optional)") or None)
        elif choice == "3":
            entries = self.service.find_activity_between(
                self._ask("From date (YYYY-MM-DD)"), self._ask("To date (YYYY-MM-DD)"))
        elif choice == "4":
            entries = None
        else:
            raise ValidationException("Choose 1, 2, 3 or 4.")
        if entries is not None:
            console.print_table(entries, columns, empty="No activity entries found.")
        console.heading("Operation counts")
        console.print_table(self.service.activity_counts(),
                            [("Operation", "operation"), ("Count", "count")], empty="No activity yet.")

    def _show_freelancers(self):
        console.print_table(self.service.list_freelancers(), [
            ("ID", "freelancer_id"), ("Name", "name"), ("Headline", "headline"), ("Skills", "skills")])


# -------------------------------------------------------------------- entry point
def build_service(settings):
    db = Database(settings).connect()
    try:
        db.fetch_one("SELECT COUNT(*) FROM Client")
    except Exception:  # noqa: BLE001
        if settings.backend == "sqlite":
            from util.db_setup import run_setup
            db.close()
            console.info("SQLite database was empty - creating schema and seed data...")
            run_setup(settings)
            db = Database(settings).connect()
        else:
            db.close()
            raise DatabaseConnectionException(
                "Connected, but the tables are missing. Run: python -m util.db_setup") from None
    activity, activity_desc = create_activity_log(settings)
    service = MarketplaceServiceImpl(db, activity, settings.commission_tiers)
    return service, db, activity_desc


def main(argv=None):
    parser = argparse.ArgumentParser(description="Gig Workforce & Freelance Talent Marketplace")
    parser.add_argument("--backend", choices=["sqlserver", "sqlite"], help="override config.ini")
    parser.add_argument("--config", help="path to a config.ini")
    parser.add_argument("--setup", action="store_true", help="(re)create schema + seed data first")
    parser.add_argument("--demo", action="store_true", help="run the scripted walkthrough and exit")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    try:
        settings = Settings.load(args.config)
        if args.backend:
            settings.backend = args.backend
            settings.validate()
        if args.setup:
            from util.db_setup import run_setup
            run_setup(settings)
            console.ok("Database reset with schema and seed data.")
        service, db, activity_desc = build_service(settings)
    except MarketplaceException as exc:
        console.error(str(exc))
        if settings_backend_hint(argv):
            console.info("No SQL Server handy? Try: python -m main.main_module --backend sqlite")
        return 2
    console.info(f"Relational database : {settings.backend}")
    console.info(f"Activity log        : {activity_desc}")
    try:
        if args.demo:
            from main.demo import run_demo
            run_demo(service)
        else:
            MainModule(service).run()
    finally:
        db.close()
    return 0


def settings_backend_hint(argv):
    return "--backend" not in (argv or sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())
