from ._base import Entity


class Proposal(Entity):
    FIELDS = ("proposal_id", "job_id", "freelancer_id", "amount", "cover_note",
              "match_score", "status", "submitted_at")
    DEFAULTS = {"status": "Pending"}
