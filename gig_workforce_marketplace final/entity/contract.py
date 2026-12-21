from ._base import Entity


class Contract(Entity):
    FIELDS = ("contract_id", "proposal_id", "status", "agreed_amount", "created_at",
              "started_at", "completed_at", "payment_status", "commission_rate",
              "commission_amount", "net_amount", "paid_at")
    DEFAULTS = {"status": "Offered", "payment_status": "Unpaid"}
