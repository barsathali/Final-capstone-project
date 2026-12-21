"""Service contract (abstract base class). The menu depends on this, not on SQL."""
from abc import ABC, abstractmethod


class MarketplaceService(ABC):
    # FR1 - registration
    @abstractmethod
    def register_client(self, name, email, company=None): ...

    @abstractmethod
    def register_freelancer(self, name, email, headline=None, hourly_rate=None): ...

    @abstractmethod
    def add_freelancer_skills(self, freelancer_id, skills): ...

    # FR2 - jobs
    @abstractmethod
    def post_job(self, client_id, title, description, budget, skills): ...

    @abstractmethod
    def browse_jobs(self, keyword=None, skill=None, status="Open"): ...

    # FR3 - proposals and ranking
    @abstractmethod
    def submit_proposal(self, job_id, freelancer_id, amount, cover_note=None): ...

    @abstractmethod
    def rank_proposals(self, job_id): ...

    # FR4 - contract and payment
    @abstractmethod
    def accept_proposal(self, proposal_id): ...

    @abstractmethod
    def activate_contract(self, contract_id): ...

    @abstractmethod
    def complete_contract(self, contract_id): ...

    @abstractmethod
    def cancel_contract(self, contract_id): ...

    @abstractmethod
    def record_payment(self, contract_id): ...

    # FR5 - reviews
    @abstractmethod
    def add_review(self, contract_id, rating, comment=None): ...

    # Reports
    @abstractmethod
    def report_top_freelancers(self, limit=None): ...

    @abstractmethod
    def report_job_fill_rate(self): ...

    @abstractmethod
    def report_skill_demand_supply(self): ...

    # Lookups used by the menu
    @abstractmethod
    def list_clients(self): ...

    @abstractmethod
    def list_freelancers(self): ...

    @abstractmethod
    def list_contracts(self): ...

    # Activity log (MongoDB)
    @abstractmethod
    def recent_activity(self, limit=10): ...

    @abstractmethod
    def find_activity_by_record(self, record_id, entity=None): ...

    @abstractmethod
    def find_activity_between(self, start_date, end_date): ...

    @abstractmethod
    def activity_counts(self): ...
