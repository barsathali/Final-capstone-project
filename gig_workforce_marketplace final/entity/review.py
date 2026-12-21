from ._base import Entity


class Review(Entity):
    FIELDS = ("review_id", "contract_id", "rating", "comment", "created_at")
