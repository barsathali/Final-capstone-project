from ._base import Entity


class Job(Entity):
    FIELDS = ("job_id", "client_id", "title", "description", "budget",
              "status", "posted_at", "skills")
    DEFAULTS = {"status": "Open", "skills": list}
