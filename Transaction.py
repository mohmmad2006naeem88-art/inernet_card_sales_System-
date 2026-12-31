from decimal import Decimal
from datetime import datetime


class Transaction:
    def __init__(self, tx_id, customer_id, amount, kind, date=None):
        self.tx_id = tx_id
        self.customer_id = customer_id
        self.amount = Decimal(str(amount))
        self.kind = kind
        self.date = date or datetime.now()
