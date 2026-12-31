from Exception.caed_status import CardStatus
from Exception.exceptions import ConflictError


class card:

    def __init__(self, code, pin_hash, status, buyer_id=None):
        self.code = code
        self.pin_hash = pin_hash
        self.status = status
        self.buyer_id = buyer_id

    def mark_sold(self, buyer_id):
        if not buyer_id:
            raise ValueError("buyer id is required to mark card as sold")
        if self.status != CardStatus.AVAILABLE:
            raise ConflictError("Card is not available for sale")
        self.buyer_id = buyer_id
        self.status = CardStatus.SOLD

    def mark_used(self):
        if self.status != CardStatus.SOLD:
            raise ConflictError("Card must be sold before marking as used")
        self.status = CardStatus.USED

    def mark_expired(self):
        if self.status in (CardStatus.USED or CardStatus.CANCELLED):
            raise ConflictError("Cannot expire used or cancelled card")
        self.status = CardStatus.EXPIRED

    def mark_expired(self):
        if self.status in (CardStatus.USED, CardStatus.CANCELLED):
            raise ConflictError("Cannot expire used or cancelled card")
        self.status = CardStatus.EXPIRED

    def release_to_stock(self):
        if self.status not in (CardStatus.SOLD, CardStatus.CANCELLED):
            raise ConflictError("Cannot release card to stock from this status")

    def to_line(self):
        if self.buyer_id is None:
            buyer_id = ""
        else:
            buyer_id = str(self.buyer_id)

        return f"{self.code} / {self.pin_hash} / {self.status.value} / {buyer_id}"

    @classmethod
    def from_line(cls, line):
        parts = []
        for part in line.strip().split("/"):
            parts.append(part.strip())

        if len(parts) != 4:
            raise ValueError("Invalid card line format")

        code = parts[0]
        pin_hash = parts[1]
        status = CardStatus(parts[2])

        if parts[3] == "":
            buyer_id = None
        else:
            buyer_id = parts[3]

        return cls(code, pin_hash, status, buyer_id)
