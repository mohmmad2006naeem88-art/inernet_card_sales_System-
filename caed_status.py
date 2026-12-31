from enum import Enum


class CardStatus(Enum):
    AVAILABLE = "available"
    SOLD = "sold"
    USED = "used"
    EXPIRED = "expired"
    CANCELLED = "cancelled"
