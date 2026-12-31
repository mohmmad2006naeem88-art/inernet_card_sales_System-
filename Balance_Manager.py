from datetime import datetime
from decimal import Decimal
from domain.Customer import Customer
from domain.Transaction import Transaction
from Exception.exceptions import InsufficientBalanceError


class Balance_Manage:
    def __init__(self, AuditLog=None, Transaction=None):
        self.Transaction = Transaction or []
        self.AuditLog = AuditLog

    def get_balance(self, customer: Customer):
        return Decimal(str(customer.balance))

    def Top_up(self, customer: Customer, amount, actor="system"):
        amount = Decimal(str(amount))
        if amount <= 0:
            raise ValueError("Amount must be greater than zero")
        customer.add_balance(amount)
        tx_id = f"TX-{len(self.Transaction) + 1}"

        tx = Transaction(
            tx_id=tx_id,
            customer_id=customer.id,
            amount=amount,
            kind="TOP_UP",
            date=datetime.now(),
        )

        self.Transaction.append(tx)
        if self.AuditLog is not None:
            self.AuditLog.add_log(
                action="TOP_UP",
                actor=actor,
                details=f"customer={customer.id}, amount={amount}, balance={customer.balance}",
            )
        return tx

    def deduct(self, customer: Customer, amount, actor="system"):
        amount = Decimal(str(amount))
        if amount <= 0:
            raise ValueError("Amount must be greater than zero")
        if not customer.active or customer.balance < amount:
            raise InsufficientBalanceError("Insufficient balance or inactive account")

        customer.deduct_balance(amount)

        tx_id = f"TX-{len(self.Transaction) + 1}"
        tx = Transaction(
            tx_id=tx_id,
            customer_id=customer.id,
            amount=amount,
            kind="DEDUCT",
            date=datetime.now(),
        )
        self.Transaction.append(tx)

        if self.AuditLog is not None:
            self.AuditLog.add_log(
                action="DEDUCT",
                actor=actor,
                details=f"customer={customer.id}, amount={amount}, balance={customer.balance}",
            )
        return tx

    def refund(self, customer: Customer, amount, actor="system"):
        amount = Decimal(str(amount))
        if amount <= 0:
            raise ValueError("Amount must be greater than zero")

        customer.add_balance(amount)

        tx_id = f"TX-{len(self.Transaction) + 1}"
        tx = Transaction(
            tx_id=tx_id,
            customer_id=customer.id,
            amount=amount,
            kind="REFUND",
            date=datetime.now(),
        )
        self.Transaction.append(tx)

        if self.AuditLog is not None:
            self.AuditLog.add_log(
                action="REFUND",
                actor=actor,
                details=f"customer={customer.id}, amount={amount}, balance={customer.balance}",
            )
        return tx
