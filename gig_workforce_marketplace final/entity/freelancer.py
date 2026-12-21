from ._base import Entity


class Freelancer(Entity):
    FIELDS = ("freelancer_id", "name", "email", "headline", "hourly_rate", "created_at")
