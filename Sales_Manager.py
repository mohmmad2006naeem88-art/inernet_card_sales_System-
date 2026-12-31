from datetime import datetime
from decimal import Decimal
from domain.Card_Batch import Card_Batch
from domain.Customer import Customer
from domain.order import order
from domain.order_Item import order_Item
from Exception.caed_status import CardStatus
from Exception.exceptions import (
    ConflictError,
    InsufficientBalanceError,
    NotFoundError,
    PermissionDeniedError,
)
from Exception.payment_status import PaymentStatus


class SalesManager:
    def __init__(self, balance_manager, AuditLog=None, orders=None):
        self.balance_manager = balance_manager
        self.AuditLog = AuditLog
        self.orders = orders or []

    def sell_card(
        self, customer: Customer, batch: Card_Batch, quantity, actor="system"
    ):
        quantity = int(quantity)
        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero")

        unit_price = Decimal(str(batch.price))
        total_amount = unit_price * quantity
        if customer is None:
            raise NotFoundError("Customer not found")

        if not isinstance(customer, Customer):
            raise ValueError("Selected user is not a customer")

        if not customer.active:
            raise ConflictError("Customer is inactive")

        if customer.balance < total_amount:
            raise InsufficientBalanceError("Insufficient balance or inactive account")
        if batch.is_expired():
            raise ConflictError("Card batch is expired")

        available_cards = []
        for card in batch.cards.values():
            if card.status == CardStatus.AVAILABLE:
                available_cards.append(card)

        if len(available_cards) < quantity:
            raise ConflictError("Not enough available cards in batch")

        tx = self.balance_manager.deduct(customer, total_amount, actor=actor)

        selected_cards = available_cards[:quantity]
        for card in selected_cards:
            card.mark_sold(customer.id)

        order_id = f"ORD-{len(self.orders) + 1}"
        item = order_Item(batch.bach_id, quantity, unit_price)
        new_order = order(order_id, customer.id, [item])
        new_order.total = total_amount
        new_order.mark_paid()

        self.orders.append(
            {
                "order": new_order,
                "tx_id": tx.tx_id,
                "cards": selected_cards,
                "created_at": datetime.now(),
            }
        )

        if self.AuditLog is not None:
            self.AuditLog.add_log(
                action="SALE_CREATE",
                actor=actor,
                details=f"order={order_id}, customer={customer.id}, qty={quantity}, total={total_amount}",
            )
        return new_order

    def redeem_card(self, customer: Customer, batch: Card_Batch, code, actor="system"):
        if not customer.active:
            raise ConflictError("Inactive customer account")
        if batch.is_expired():
            raise ConflictError("Card batch is expired")

        card = batch.cards.get(code)
        if card is None:
            raise NotFoundError("Card code not found in batch")
        if card.status != CardStatus.SOLD:
            raise ConflictError("Card must be sold before redeeming")
        if card.buyer_id is None or str(card.buyer_id) != str(customer.id):
            raise ConflictError("Card belongs to another customer")

        card.mark_used()

        if self.AuditLog is not None:
            self.AuditLog.add_log(
                action="CARD_REDEEM",
                actor=actor,
                details=f"code={card.code}, batch={batch.bach_id}, customer={customer.id}",
            )
        return card

    def cancel_order(self, customer: Customer, order_record, actor="system"):
        my_order = order_record["order"]

        if str(my_order.customer_id) != str(customer.id):
            raise PermissionDeniedError("Order belongs to another customer")
        if my_order.status == PaymentStatus.REFUNDED:
            raise ConflictError("Order is already refunded")
        if my_order.status != PaymentStatus.PAID:
            raise ConflictError("Only paid orders can be cancelled")

        cards = order_record.get("cards", [])
        for c in cards:
            if c.status != CardStatus.SOLD:
                raise ConflictError("Cannot cancel: some cards were already used")

        refund_amount = Decimal(str(my_order.total))
        refund_tx = self.balance_manager.refund(customer, refund_amount, actor=actor)

        for c in cards:
            c.release_to_stock()

        my_order.mark_refunded()

        if self.AuditLog is not None:
            details = (
                f"order={my_order.order_id}, "
                f"customer={customer.id}, "
                f"refund_tx={refund_tx.tx_id}"
            )
            self.AuditLog.add_log("SALE_CANCEL", actor, details)

        return my_order

    def daily_total(self, target_date=None):
        if target_date is None:
            day = datetime.now().date()
        else:
            try:
                day = target_date.date()
            except AttributeError:
                day = target_date

        total = Decimal("0")
        for record in self.orders:
            created_at = record.get("created_at")
            if created_at is not None and created_at.date() == day:
                ord = record["order"]
                if ord.status == PaymentStatus.PAID:
                    total += Decimal(str(ord.total))
        return total
