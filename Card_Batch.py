from datetime import datetime
from Exception.caed_status import CardStatus
from decimal import Decimal
from Exception.exceptions import DuplicateError


class Card_Batch:
    def __init__(
        self, batch_id, provider, price, gb, days, cards=None, created_at=None
    ):
        self.bach_id = batch_id
        self.provider = provider
        self.price = Decimal(str(price))
        self.gb = gb
        self.days = days
        self.cards = cards or {}
        self.created_at = created_at or datetime.now()

    def add_card(self, card):
        if card.code in self.cards:
            raise DuplicateError("Card code already exists")
        self.cards[card.code] = card

    def available_count(self):
        count = 0
        for card in self.cards.values():
            if card.status == CardStatus.AVAILABLE:
                count += 1
        return count

    def is_expired(self):
        elapsed = datetime.now() - self.created_at
        return elapsed.days >= self.days
