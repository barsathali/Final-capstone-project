from ._base import Entity


class Client(Entity):
    FIELDS = ("client_id", "name", "email", "company", "created_at")
