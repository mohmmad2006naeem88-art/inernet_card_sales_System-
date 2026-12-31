from decimal import Decimal
from Exception.payment_status import PaymentStatus
from Exception.exceptions import ConflictError


class order:
    def __init__(
        self,
        order_id,
        customer_id,
        Items=None,
        status=None,
    ):
        self.order_id = order_id
        self.customer_id = customer_id
        self.Items = Items or []
        self.status = status or PaymentStatus.UNPAID
        self.total = Decimal("0")
        if self.Items:
            self.calc_total()

    def add_Item(self, Item):
        self.Items.append(Item)
        self.calc_total()

    def calc_total(self):
        total = Decimal("0")
        for Item in self.Items:
            total += Item.sub_total()
        self.total = total
        return self.total

    def mark_paid(self):
        if self.status != PaymentStatus.UNPAID:
            raise ConflictError("Order cannot be paid")
        self.status = PaymentStatus.PAID

    def mark_refunded(self):
        if self.status != PaymentStatus.PAID:
            raise ConflictError("Only paid orders can be refunded")
        self.status = PaymentStatus.REFUNDED
