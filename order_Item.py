from decimal import Decimal


class order_Item:
    def __init__(self, batch_id, qty, unit_price):
        self.batch_id = batch_id
        self.qty = int(qty)
        if self.qty <= 0:
            raise ValueError("Quantity must be positive")
        self.unit_price = Decimal(str(unit_price))

    def sub_total(self):
        return self.unit_price * self.qty
