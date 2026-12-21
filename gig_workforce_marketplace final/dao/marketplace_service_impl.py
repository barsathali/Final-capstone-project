"""SQL implementation of the marketplace service.

Rules enforced here (and backed by database constraints):
  BR1 one accepted proposal per job   - guarded UPDATE in a transaction + filtered unique index
  BR2 one proposal per freelancer/job - service check + UNIQUE(job_id, freelancer_id)
  BR3 one review, after completion    - status check + UNIQUE(contract_id)
  BR4 tiered commission               - tier looked up from lifetime paid earnings
"""
import logging
from datetime import timedelta

from dao.marketplace_service import MarketplaceService
from entity import Client, Contract, Freelancer, Job, Proposal, Review
from exception import (
    DuplicatePaymentException, DuplicateProposalException, DuplicateRecordException,
    DuplicateReviewException, JobAlreadyFilledException, JobNotOpenException,
    PaymentNotAllowedException, ProposalAlreadyAcceptedException, RecordNotFoundException,
    ReviewNotAllowedException, ValidationException,
)
from util import calculations as calc
from util import validators as v

logger = logging.getLogger("marketplace")


class MarketplaceServiceImpl(MarketplaceService):
    def __init__(self, db, activity_log, commission_tiers):
        self._db = db
        self._activity = activity_log
        self._tiers = sorted(commission_tiers)
        self._log_warnings = []

    # ------------------------------------------------------------------ helpers
    def _log(self, operation, record_id, performed_by, details, entity):
        """Audit logging must never undo a committed SQL operation: report and move on."""
        try:
            self._activity.log(operation, record_id, performed_by, details, entity)
        except Exception as exc:  # noqa: BLE001
            message = f"Activity log write failed for {operation} #{record_id}: {exc}"
            logger.warning(message)
            self._log_warnings.append(message)

    def pop_log_warnings(self):
        warnings, self._log_warnings = self._log_warnings, []
        return warnings

    @staticmethod
    def _require(tx, sql, params, label, ident):
        row = tx.fetch_one(sql, params)
        if row is None:
            raise RecordNotFoundException(f"{label} {ident} was not found.")
        return row

    @staticmethod
    def _money(value):
        return None if value is None else calc.to_money(value)

    @staticmethod
    def _skill_names(tx, link_table, key_col, key):
        rows = tx.fetch_all(
            f"SELECT s.name FROM {link_table} l JOIN Skill s ON s.skill_id = l.skill_id "
            f"WHERE l.{key_col} = ? ORDER BY s.name", (key,))
        return [r[0] for r in rows]

    @staticmethod
    def _resolve_skills(tx, names):
        """Get-or-create skills (case-insensitive). Returns [(skill_id, canonical_name)]."""
        resolved = []
        for name in names:
            row = tx.fetch_one("SELECT skill_id, name FROM Skill WHERE name = ?", (name,))
            if row is None:
                row = (tx.insert("INSERT INTO Skill (name) VALUES (?)", (name,)), name)
            resolved.append(row)
        return resolved

    # ------------------------------------------------------------------ FR1
    def register_client(self, name, email, company=None):
        name = v.require_text(name, "Name", 100)
        email = v.validate_email(email)
        company = v.require_text(company, "Company", 120, required=False)
        now = self._db.now()
        try:
            with self._db.transaction() as tx:
                if tx.fetch_one("SELECT 1 FROM Client WHERE email = ?", (email,)):
                    raise DuplicateRecordException(f"A client with email {email} already exists.")
                cid = tx.insert("INSERT INTO Client (name, email, company, created_at) "
                                "VALUES (?, ?, ?, ?)", (name, email, company, now))
        except self._db.integrity_errors:
            raise DuplicateRecordException(f"A client with email {email} already exists.") from None
        self._log("CLIENT_REGISTERED", cid, f"client:{cid}", {"name": name, "email": email}, "Client")
        return Client(cid, name, email, company, now)

    def register_freelancer(self, name, email, headline=None, hourly_rate=None):
        name = v.require_text(name, "Name", 100)
        email = v.validate_email(email)
        headline = v.require_text(headline, "Headline", 150, required=False)
        rate = v.validate_amount(hourly_rate, "Hourly rate", required=False)
        now = self._db.now()
        try:
            with self._db.transaction() as tx:
                if tx.fetch_one("SELECT 1 FROM Freelancer WHERE email = ?", (email,)):
                    raise DuplicateRecordException(
                        f"A freelancer with email {email} already exists.")
                fid = tx.insert(
                    "INSERT INTO Freelancer (name, email, headline, hourly_rate, created_at) "
                    "VALUES (?, ?, ?, ?, ?)", (name, email, headline, rate, now))
        except self._db.integrity_errors:
            raise DuplicateRecordException(
                f"A freelancer with email {email} already exists.") from None
        self._log("FREELANCER_REGISTERED", fid, f"freelancer:{fid}",
                  {"name": name, "email": email}, "Freelancer")
        return Freelancer(fid, name, email, headline, rate, now)

    def add_freelancer_skills(self, freelancer_id, skills):
        fid = v.validate_id(freelancer_id, "Freelancer ID")
        names = v.parse_skill_list(skills)
        added = []
        with self._db.transaction() as tx:
            self._require(tx, "SELECT freelancer_id FROM Freelancer WHERE freelancer_id = ?",
                          (fid,), "Freelancer", fid)
            for skill_id, canonical in self._resolve_skills(tx, names):
                exists = tx.fetch_one(
                    "SELECT 1 FROM FreelancerSkill WHERE freelancer_id = ? AND skill_id = ?",
                    (fid, skill_id))
                if not exists:
                    tx.execute("INSERT INTO FreelancerSkill (freelancer_id, skill_id) VALUES (?, ?)",
                               (fid, skill_id))
                    added.append(canonical)
            all_skills = self._skill_names(tx, "FreelancerSkill", "freelancer_id", fid)
        if added:
            self._log("SKILLS_ASSIGNED", fid, f"freelancer:{fid}", {"added": added}, "Freelancer")
        return {"added": added, "all_skills": all_skills}

    # ------------------------------------------------------------------ FR2
    def post_job(self, client_id, title, description, budget, skills):
        cid = v.validate_id(client_id, "Client ID")
        title = v.require_text(title, "Title", 150)
        description = v.require_text(description, "Description", 1000)
        budget = v.validate_amount(budget, "Budget")
        names = v.parse_skill_list(skills, min_count=1)
        now = self._db.now()
        with self._db.transaction() as tx:
            self._require(tx, "SELECT client_id FROM Client WHERE client_id = ?",
                          (cid,), "Client", cid)
            jid = tx.insert(
                "INSERT INTO Job (client_id, title, description, budget, status, posted_at) "
                "VALUES (?, ?, ?, ?, 'Open', ?)", (cid, title, description, budget, now))
            canonical = []
            for skill_id, name in self._resolve_skills(tx, names):
                tx.execute("INSERT INTO JobSkill (job_id, skill_id) VALUES (?, ?)", (jid, skill_id))
                canonical.append(name)
        self._log("JOB_POSTED", jid, f"client:{cid}",
                  {"client_id": cid, "title": title, "budget": budget, "skills": canonical}, "Job")
        return Job(jid, cid, title, description, budget, "Open", now, sorted(canonical))

    def browse_jobs(self, keyword=None, skill=None, status="Open"):
        if status not in ("Open", "Filled", "Closed", "All"):
            raise ValidationException("Status must be Open, Filled, Closed or All.")
        sql = ["SELECT j.job_id, j.title, j.budget, j.status, j.posted_at, c.name, "
               "(SELECT COUNT(*) FROM Proposal p WHERE p.job_id = j.job_id) "
               "FROM Job j JOIN Client c ON c.client_id = j.client_id WHERE 1 = 1"]
        params = []
        if status != "All":
            sql.append("AND j.status = ?")
            params.append(status)
        keyword = v.require_text(keyword, "Keyword", 60, required=False)
        if keyword:
            sql.append("AND (j.title LIKE ? OR j.description LIKE ?)")
            params += [f"%{keyword}%", f"%{keyword}%"]
        skill = v.require_text(skill, "Skill", 60, required=False)
        if skill:
            sql.append("AND EXISTS (SELECT 1 FROM JobSkill js JOIN Skill s ON s.skill_id = js.skill_id "
                       "WHERE js.job_id = j.job_id AND s.name = ?)")
            params.append(skill)
        sql.append("ORDER BY j.posted_at DESC, j.job_id DESC")
        with self._db.transaction() as tx:
            rows = tx.fetch_all(" ".join(sql), params)
            return [{"job_id": r[0], "title": r[1], "budget": self._money(r[2]), "status": r[3],
                     "posted_at": r[4], "client": r[5], "proposals": r[6],
                     "skills": self._skill_names(tx, "JobSkill", "job_id", r[0])} for r in rows]

    # ------------------------------------------------------------------ FR3
    def submit_proposal(self, job_id, freelancer_id, amount, cover_note=None):
        jid = v.validate_id(job_id, "Job ID")
        fid = v.validate_id(freelancer_id, "Freelancer ID")
        amount = v.validate_amount(amount, "Proposed amount")
        cover_note = v.require_text(cover_note, "Cover note", 1000, required=False)
        now = self._db.now()
        try:
            with self._db.transaction() as tx:
                job = self._require(tx, "SELECT job_id, status FROM Job WHERE job_id = ?",
                                    (jid,), "Job", jid)
                self._require(tx, "SELECT freelancer_id FROM Freelancer WHERE freelancer_id = ?",
                              (fid,), "Freelancer", fid)
                if job[1] != "Open":
                    raise JobNotOpenException(f"Job {jid} is {job[1]} and not accepting proposals.")
                if tx.fetch_one("SELECT 1 FROM Proposal WHERE job_id = ? AND freelancer_id = ?",
                                (jid, fid)):
                    raise DuplicateProposalException(
                        f"Freelancer {fid} has already submitted a proposal for job {jid}.")
                score = calc.match_score(self._skill_names(tx, "JobSkill", "job_id", jid),
                                         self._skill_names(tx, "FreelancerSkill", "freelancer_id", fid))
                pid = tx.insert(
                    "INSERT INTO Proposal (job_id, freelancer_id, amount, cover_note, match_score, "
                    "status, submitted_at) VALUES (?, ?, ?, ?, ?, 'Pending', ?)",
                    (jid, fid, amount, cover_note, score, now))
        except self._db.integrity_errors:  # lost a race against the UNIQUE constraint
            raise DuplicateProposalException(
                f"Freelancer {fid} has already submitted a proposal for job {jid}.") from None
        self._log("PROPOSAL_SUBMITTED", pid, f"freelancer:{fid}",
                  {"job_id": jid, "freelancer_id": fid, "match_score": float(score),
                   "amount": amount}, "Proposal")
        return Proposal(pid, jid, fid, amount, cover_note, score, "Pending", now)

    def rank_proposals(self, job_id):
        jid = v.validate_id(job_id, "Job ID")
        with self._db.transaction() as tx:
            self._require(tx, "SELECT job_id FROM Job WHERE job_id = ?", (jid,), "Job", jid)
            required = self._skill_names(tx, "JobSkill", "job_id", jid)
            rows = tx.fetch_all(
                "SELECT p.proposal_id, p.freelancer_id, f.name, p.amount, p.status, p.submitted_at, "
                "(SELECT AVG(r.rating * 1.0) FROM Review r "
                " JOIN Contract c ON c.contract_id = r.contract_id "
                " JOIN Proposal p2 ON p2.proposal_id = c.proposal_id "
                " WHERE p2.freelancer_id = f.freelancer_id) "
                "FROM Proposal p JOIN Freelancer f ON f.freelancer_id = p.freelancer_id "
                "WHERE p.job_id = ?", (jid,))
            ranked = []
            for pid, fid, fname, amount, status, submitted, rating in rows:
                offered = self._skill_names(tx, "FreelancerSkill", "freelancer_id", fid)
                have = {s.lower() for s in offered}
                ranked.append({
                    "proposal_id": pid, "freelancer_id": fid, "freelancer": fname,
                    "amount": self._money(amount), "status": status, "submitted_at": submitted,
                    "match_score": calc.match_score(required, offered),
                    "matched": [s for s in required if s.lower() in have],
                    "required": len(required), "avg_rating": self._money(rating),
                })
        # score DESC, rating DESC, earliest proposal first, lowest id: deterministic.
        ranked.sort(key=lambda r: (-r["match_score"], -(r["avg_rating"] or 0),
                                   str(r["submitted_at"]), r["proposal_id"]))
        for position, row in enumerate(ranked, start=1):
            row["rank"] = position
        return ranked

    # ------------------------------------------------------------------ FR4
    def accept_proposal(self, proposal_id):
        pid = v.validate_id(proposal_id, "Proposal ID")
        now = self._db.now()
        with self._db.transaction() as tx:  # everything below commits or rolls back together
            prop = self._require(
                tx, "SELECT proposal_id, job_id, freelancer_id, amount, status FROM Proposal "
                    "WHERE proposal_id = ?", (pid,), "Proposal", pid)
            _, jid, fid, amount, status = prop
            if status == "Accepted":
                raise ProposalAlreadyAcceptedException(f"Proposal {pid} was already accepted.")
            if status == "Rejected":
                raise ValidationException(f"Proposal {pid} was rejected and cannot be accepted.")
            # Guarded update: only one transaction can flip Open -> Filled.
            tx.execute("UPDATE Job SET status = 'Filled' WHERE job_id = ? AND status = 'Open'", (jid,))
            if tx.rowcount != 1:
                raise JobAlreadyFilledException(
                    f"Job {jid} is not open; a proposal was already accepted or the job is closed.")
            tx.execute("UPDATE Proposal SET status = 'Accepted' "
                       "WHERE proposal_id = ? AND status = 'Pending'", (pid,))
            if tx.rowcount != 1:
                raise ProposalAlreadyAcceptedException(f"Proposal {pid} could not be accepted.")
            tx.execute("UPDATE Proposal SET status = 'Rejected' "
                       "WHERE job_id = ? AND proposal_id <> ? AND status = 'Pending'", (jid, pid))
            rejected = tx.rowcount
            cid = tx.insert(
                "INSERT INTO Contract (proposal_id, status, agreed_amount, payment_status, created_at) "
                "VALUES (?, 'Offered', ?, 'Unpaid', ?)", (pid, amount, now))
        self._log("PROPOSAL_ACCEPTED", pid, f"job:{jid}",
                  {"job_id": jid, "freelancer_id": fid, "contract_id": cid,
                   "rejected_others": rejected}, "Proposal")
        return Contract(cid, pid, "Offered", calc.to_money(amount), now, payment_status="Unpaid")

    def _change_status(self, contract_id, target):
        cid = v.validate_id(contract_id, "Contract ID")
        now = self._db.now()
        with self._db.transaction() as tx:
            row = self._require(
                tx, "SELECT c.status, p.job_id, p.freelancer_id FROM Contract c "
                    "JOIN Proposal p ON p.proposal_id = c.proposal_id WHERE c.contract_id = ?",
                (cid,), "Contract", cid)
            current, jid, fid = row
            calc.ensure_transition(current, target)
            stamp = {"Active": "started_at", "Completed": "completed_at"}.get(target)
            set_clause = "status = ?" + (f", {stamp} = ?" if stamp else "")
            params = [target] + ([now] if stamp else []) + [cid, current]
            tx.execute(f"UPDATE Contract SET {set_clause} WHERE contract_id = ? AND status = ?", params)
            if tx.rowcount != 1:
                raise ValidationException(f"Contract {cid} changed while updating; try again.")
            if target == "Cancelled":
                tx.execute("UPDATE Job SET status = 'Closed' WHERE job_id = ?", (jid,))
        self._log(f"CONTRACT_{target.upper()}", cid, f"freelancer:{fid}",
                  {"from": current, "to": target, "job_id": jid}, "Contract")
        return {"contract_id": cid, "from": current, "to": target}

    def activate_contract(self, contract_id):
        return self._change_status(contract_id, "Active")

    def complete_contract(self, contract_id):
        return self._change_status(contract_id, "Completed")

    def cancel_contract(self, contract_id):
        return self._change_status(contract_id, "Cancelled")

    def record_payment(self, contract_id):
        cid = v.validate_id(contract_id, "Contract ID")
        now = self._db.now()
        with self._db.transaction() as tx:
            status, paid, amount, fid = self._require(
                tx, "SELECT c.status, c.payment_status, c.agreed_amount, p.freelancer_id "
                    "FROM Contract c JOIN Proposal p ON p.proposal_id = c.proposal_id "
                    "WHERE c.contract_id = ?", (cid,), "Contract", cid)
            if paid == "Paid":
                raise DuplicatePaymentException(f"Payment for contract {cid} is already recorded.")
            if status != "Completed":
                raise PaymentNotAllowedException(
                    f"Contract {cid} is {status}; payment is allowed only when it is Completed.")
            lifetime_raw = tx.fetch_one(
                "SELECT COALESCE(SUM(c.agreed_amount), 0) FROM Contract c "
                "JOIN Proposal p ON p.proposal_id = c.proposal_id "
                "WHERE p.freelancer_id = ? AND c.payment_status = 'Paid'", (fid,))[0]
            lifetime = calc.to_money(lifetime_raw)
            rate = calc.commission_rate_for(lifetime, self._tiers)
            gross = calc.to_money(amount)
            commission, net = calc.calculate_commission(gross, rate)
            tx.execute(
                "UPDATE Contract SET payment_status = 'Paid', commission_rate = ?, "
                "commission_amount = ?, net_amount = ?, paid_at = ? "
                "WHERE contract_id = ? AND payment_status = 'Unpaid'",
                (rate, commission, net, now, cid))
            if tx.rowcount != 1:
                raise DuplicatePaymentException(f"Payment for contract {cid} is already recorded.")
        result = {"contract_id": cid, "freelancer_id": fid, "gross": gross, "rate": rate,
                  "commission": commission, "net": net, "lifetime_before": lifetime}
        self._log("PAYMENT_RECORDED", cid, f"freelancer:{fid}",
                  {"gross": gross, "rate": rate, "commission": commission, "net": net}, "Contract")
        return result

    # ------------------------------------------------------------------ FR5
    def add_review(self, contract_id, rating, comment=None):
        cid = v.validate_id(contract_id, "Contract ID")
        rating = v.validate_rating(rating)
        comment = v.require_text(comment, "Comment", 500, required=False)
        now = self._db.now()
        try:
            with self._db.transaction() as tx:
                status, client_id, fid = self._require(
                    tx, "SELECT c.status, j.client_id, p.freelancer_id FROM Contract c "
                        "JOIN Proposal p ON p.proposal_id = c.proposal_id "
                        "JOIN Job j ON j.job_id = p.job_id WHERE c.contract_id = ?",
                    (cid,), "Contract", cid)
                if status != "Completed":
                    raise ReviewNotAllowedException(
                        f"Contract {cid} is {status}; a review is allowed only after completion.")
                if tx.fetch_one("SELECT 1 FROM Review WHERE contract_id = ?", (cid,)):
                    raise DuplicateReviewException(f"Contract {cid} already has a review.")
                rid = tx.insert("INSERT INTO Review (contract_id, rating, comment, created_at) "
                                "VALUES (?, ?, ?, ?)", (cid, rating, comment, now))
        except self._db.integrity_errors:
            raise DuplicateReviewException(f"Contract {cid} already has a review.") from None
        self._log("REVIEW_ADDED", rid, f"client:{client_id}",
                  {"contract_id": cid, "freelancer_id": fid, "rating": rating}, "Review")
        return Review(rid, cid, rating, comment, now)

    # ------------------------------------------------------------------ reports
    def report_top_freelancers(self, limit=None):
        rows = self._db.fetch_all(
            "SELECT freelancer_id, name, paid_contracts, gross_earnings, net_earnings, "
            "avg_rating, review_count FROM vw_top_freelancers "
            "ORDER BY net_earnings DESC, avg_rating DESC, name ASC")
        result = [{"rank": i, "freelancer_id": r[0], "name": r[1], "paid_contracts": r[2],
                   "gross_earnings": self._money(r[3]), "net_earnings": self._money(r[4]),
                   "avg_rating": self._money(r[5]), "review_count": r[6]}
                  for i, r in enumerate(rows, start=1)]
        return result[:limit] if limit else result

    def report_job_fill_rate(self):
        row = self._db.fetch_one(
            "SELECT eligible_jobs, filled_jobs, open_jobs, fill_rate_pct FROM vw_job_fill_rate")
        eligible, filled, opened, pct = row
        return {"eligible_jobs": eligible or 0, "filled_jobs": filled or 0,
                "open_jobs": opened or 0,
                "fill_rate_pct": calc.to_money(pct) if pct is not None else calc.to_money(0)}

    def report_skill_demand_supply(self):
        rows = self._db.fetch_all(
            "SELECT skill_id, skill_name, jobs_requesting, freelancers_offering, demand_supply_gap "
            "FROM vw_skill_demand_supply ORDER BY demand_supply_gap DESC, skill_name ASC")
        out = []
        for sid, name, demand, supply, gap in rows:
            out.append({"skill_id": sid, "skill": name, "jobs_requesting": demand,
                        "freelancers_offering": supply, "gap": gap,
                        "status": "Shortage" if gap > 0 else ("Surplus" if gap < 0 else "Balanced")})
        return out

    # ------------------------------------------------------------------ lookups
    def list_clients(self):
        rows = self._db.fetch_all("SELECT client_id, name, email, company FROM Client ORDER BY client_id")
        return [{"client_id": r[0], "name": r[1], "email": r[2], "company": r[3]} for r in rows]

    def list_freelancers(self):
        rows = self._db.fetch_all(
            "SELECT f.freelancer_id, f.name, f.headline, f.email FROM Freelancer f ORDER BY f.freelancer_id")
        with self._db.transaction() as tx:
            return [{"freelancer_id": r[0], "name": r[1], "headline": r[2], "email": r[3],
                     "skills": self._skill_names(tx, "FreelancerSkill", "freelancer_id", r[0])}
                    for r in rows]

    def list_contracts(self):
        rows = self._db.fetch_all(
            "SELECT c.contract_id, j.title, f.name, c.agreed_amount, c.status, c.payment_status "
            "FROM Contract c JOIN Proposal p ON p.proposal_id = c.proposal_id "
            "JOIN Job j ON j.job_id = p.job_id JOIN Freelancer f ON f.freelancer_id = p.freelancer_id "
            "ORDER BY c.contract_id")
        return [{"contract_id": r[0], "job": r[1], "freelancer": r[2],
                 "amount": self._money(r[3]), "status": r[4], "payment": r[5]} for r in rows]

    # ------------------------------------------------------------------ activity log
    def recent_activity(self, limit=10):
        return self._activity.recent(limit)

    def find_activity_by_record(self, record_id, entity=None):
        return self._activity.find_by_record(v.validate_id(record_id, "Record ID"), entity)

    def find_activity_between(self, start_date, end_date):
        start = start_date if hasattr(start_date, "year") else v.parse_date(start_date, "Start date")
        end = end_date if hasattr(end_date, "year") else v.parse_date(end_date, "End date")
        if end < start:
            raise ValidationException("End date must not be before start date.")
        return self._activity.find_by_date_range(start, end + timedelta(days=1))

    def activity_counts(self):
        return self._activity.count_by_operation()
