from domain.User import User
from Exception.exceptions import InsufficientBalanceError
from decimal import Decimal
from Exception.User_role import UserRole


class Customer(User):
    def __init__(
        self, id, name, phone, role, customer_no, balance=Decimal(0), active=True
    ):
        super().__init__(id, name, phone, role)
        self.customer_no = customer_no
        self.balance = Decimal(str(balance))
        self.active = active

    def can_pay(self, amount):
        amount = Decimal(str(amount))
        return self.active and amount > 0 and self.balance >= amount

    def add_balance(self, amount):
        amount = Decimal(str(amount))
        if amount <= 0:
            raise ValueError("Amount must be positive")
        self.balance += amount

    def deduct_balance(self, amount):
        amount = Decimal(str(amount))
        if amount <= 0:
            raise ValueError("Amount must be positive")
        if not self.active or self.balance < amount:
            raise InsufficientBalanceError("Insufficient balance or inactive account")
        self.balance -= amount

    def to_line(self):
        if self.active:
            active = "1"
        else:
            active = "0"

        return f"{self.id} / {self.name} / {self.phone} / {self.role.value} / {self.customer_no} / {self.balance} / {active}"

    @classmethod
    def from_line(cls, line):
        parts = []
        for part in line.strip().split("/"):
            parts.append(part.strip())

        id = int(parts[0])
        name = parts[1]
        phone = parts[2]
        role = UserRole(parts[3])
        customer_no = parts[4]
        balance = Decimal(parts[5])
        active = parts[6] == "1"

        return cls(id, name, phone, role, customer_no, balance, active)
