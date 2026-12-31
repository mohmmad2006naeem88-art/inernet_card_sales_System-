import hashlib
import random
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation

from Exception.caed_status import CardStatus
from Exception.exceptions import (
    ConflictError,
    DuplicateError,
    InsufficientBalanceError,
    NotFoundError,
    PermissionDeniedError,
)
from Exception.payment_status import PaymentStatus
from Exception.User_role import UserRole
from domain.Card_Batch import Card_Batch
from domain.card import card
from domain.Customer import Customer
from Service.Card_System import CardSystem

STAFF = [UserRole.ADMIN, UserRole.SELLER]
ADMIN = [UserRole.ADMIN]
CUSTOMER = [UserRole.CUSTOMER]

ERRORS = (
    ConflictError,
    DuplicateError,
    InsufficientBalanceError,
    NotFoundError,
    PermissionDeniedError,
    ValueError,
)


def ask(text):
    return input(f"{text}: ").strip()


def ask_int(text):
    try:
        return int(ask(text))
    except ValueError:
        raise ValueError("Please enter a whole number")


def ask_decimal(text):
    try:
        return Decimal(ask(text))
    except InvalidOperation:
        raise ValueError("Please enter a valid number")


def make_card_code(used_codes):
    while True:
        code = str(random.randint(10**15, 10**16 - 1))
        if code not in used_codes:
            return code


def make_pin_hash():
    pin = f"{random.randint(0, 9999):04d}"
    return hashlib.sha256(pin.encode()).hexdigest()


class ConsoleUI:
    def __init__(self, system: CardSystem):
        self.system = system
        self.user = None

    def main(self):
        self.user = self.system.find_user(ask("User ID or customer number"))
        if self.user is None or not self.user.active:
            print("Login failed")
            return

        print(f"Welcome {self.user.name}")

        while True:
            options = self.get_options()
            self.show_menu(options)

            choice = ask("Choose")
            if choice == "0":
                print("Goodbye")
                break
            if choice not in options:
                print("Invalid choice")
                continue

            try:
                changed = options[choice][1]()
                if changed:
                    self.system.save(actor=str(self.user.id))
                    print("Saved")
            except ERRORS as error:
                print("Error:", error)
            print()

    def get_options(self):
        if self.user.role == UserRole.CUSTOMER:
            return {
                "1": ("Redeem card code", self.redeem_card),
                "2": ("View my balance", self.show_my_balance),
                "3": ("My order history", self.show_my_orders),
                "4": ("Cancel order", self.cancel_my_order),
            }

        return {
            "1": ("Sell cards", self.sell_cards),
            "2": ("Top up customer balance", self.top_up),
            "3": ("Cancel order", self.cancel_customer_order),
            "4": ("Create new customer", self.create_customer),
            "5": ("Add new card batch", self.add_batch),
            "6": ("View batches and remaining stock", self.show_batches),
            "7": ("View orders", self.show_orders),
            "8": ("View customer balance", self.show_customer_balance),
            "9": ("Sales report (today / last 7 days)", self.sales_report),
            "10": ("Enable / disable user", self.toggle_user),
        }

    def show_menu(self, options):
        if self.user.role == UserRole.CUSTOMER:
            title = "CUSTOMER MENU"
        else:
            title = "ADMIN / SELLER MENU"

        line = "=" * 45

        print()
        print(line)
        print(title.center(45))
        print(line)

        for key, (label, _) in options.items():
            print(f"{key})==> {label}")

        print("  0) Exit")
        print("-" * 45)

    def ask_customer(self):
        customer = self.system.find_user(ask("Customer ID"))
        if not isinstance(customer, Customer):
            raise NotFoundError("Customer not found")
        return customer

    def ask_batch(self):
        if not self.system.batches:
            raise NotFoundError("No batches yet")
        for batch in self.system.batches.values():
            print(
                f"  {batch.bach_id} | {batch.provider} | {batch.price} | {batch.gb}GB | {batch.days} days | available {batch.available_count()}"
            )
        batch = self.system.batches.get(ask("Batch ID"))
        if batch is None:
            raise NotFoundError("Batch not found")
        return batch

    def find_order(self, order_id):
        for record in self.system.sales_manager.orders:
            if record["order"].order_id == order_id:
                return record
        raise NotFoundError("Order not found")

    def next_user_id(self):
        biggest = 0
        for key in self.system.users:
            if key.isdigit():
                number = int(key)
                if number > biggest:
                    biggest = number
        return biggest + 1

    def sell_cards(self):
        self.system.require_role(self.user, STAFF)
        customer = self.ask_customer()
        batch = self.ask_batch()
        quantity = ask_int("Quantity")

        order = self.system.sales_manager.sell_card(
            customer, batch, quantity, actor=str(self.user.id)
        )
        record = self.find_order(order.order_id)

        print(f"Order {order.order_id} done. Total: {order.total}")
        print("Card codes:")
        for c in record["cards"]:
            print(f"  {c.code}")
        return True

    def top_up(self):
        self.system.require_role(self.user, STAFF)
        customer = self.ask_customer()
        amount = ask_decimal("Amount")

        self.system.balance_manager.Top_up(customer, amount, actor=str(self.user.id))
        print(f"New balance: {customer.balance}")
        return True

    def cancel_customer_order(self):
        self.system.require_role(self.user, STAFF)
        customer = self.ask_customer()
        record = self.find_order(ask("Order ID"))

        if str(record["order"].customer_id) != str(customer.id):
            raise ConflictError("This order does not belong to this customer")

        self.system.sales_manager.cancel_order(
            customer, record, actor=str(self.user.id)
        )
        print("Order cancelled and amount refunded")
        return True

    def create_customer(self):
        self.system.require_role(self.user, STAFF)
        new_id = self.next_user_id()
        name = ask("Customer name")
        phone = ask("Phone number")
        customer_no = ask("Customer number (leave empty for automatic)") or str(new_id)

        if self.system.find_user(customer_no) is not None:
            raise DuplicateError("Customer number already in use")

        customer = Customer(new_id, name, phone, UserRole.CUSTOMER, customer_no)
        self.system.register_user(customer, actor=str(self.user.id))
        print(f"Customer {name} created. ID: {new_id}, number: {customer_no}")
        return True

    def add_batch(self):
        self.system.require_role(self.user, ADMIN)

        batch_id = ask("Batch ID")
        if batch_id in self.system.batches:
            raise DuplicateError("Batch ID already in use")

        provider = ask("Provider ")
        price = ask_decimal("Price")
        gb = ask_int("Internet size in GB")
        days = ask_int("Number of days")
        count = ask_int("Number of cards")
        if count <= 0:
            raise ValueError("Number of cards must be greater than zero")

        batch = Card_Batch(batch_id, provider, price, gb, days)
        used_codes = set()
        for b in self.system.batches.values():
            for c in b.cards:
                used_codes.add(c)
        new_codes = []

        for _ in range(count):
            code = make_card_code(used_codes)
            used_codes.add(code)
            batch.add_card(card(code, make_pin_hash(), CardStatus.AVAILABLE))
            new_codes.append(code)

        filename = f"codes_{batch_id}.txt"
        with open(filename, "w", encoding="utf-8") as file:
            file.write("\n".join(new_codes))

        self.system.add_batch(batch, actor=str(self.user.id))

        print(f"Created {count} cards in batch {batch_id}")
        print(f"Codes saved to {filename}")
        return True

    def show_batches(self):
        self.system.require_role(self.user, STAFF)
        if not self.system.batches:
            print("No batches yet")
            return False

        for b in self.system.batches.values():
            if b.is_expired():
                status = "Expired"
            else:
                status = "Active"
            print(
                f"{b.bach_id} | {b.provider} | {b.price} | {b.gb}GB | {b.days} days | "
                f"available {b.available_count()} of {len(b.cards)} | {status}"
            )
        return False

    def show_orders(self):
        self.system.require_role(self.user, STAFF)
        if not self.system.sales_manager.orders:
            print("No orders yet")
            return False

        for record in self.system.sales_manager.orders:
            order = record["order"]
            customer = self.system.users.get(str(order.customer_id))
            if customer:
                name = customer.name
            else:
                name = order.customer_id
            when = record["created_at"].strftime("%Y-%m-%d %H:%M")
            print(
                f"{order.order_id} | {when} | {name} | {order.total} | {order.status.value}"
            )
        return False

    def show_customer_balance(self):
        self.system.require_role(self.user, STAFF)
        customer = self.ask_customer()
        if customer.active:
            status = "Active"
        else:
            status = "Disabled"
        print(f"Name: {customer.name}")
        print(f"Balance: {customer.balance}")
        print(f"Status: {status}")
        return False

    def sales_report(self):
        self.system.require_role(self.user, STAFF)
        print("1) Today")
        print("2) Last 7 days")
        choice = ask("Choose")

        now = datetime.now()
        if choice == "1":
            start = now.replace(hour=0, minute=0, second=0)
            label = "Today"
        elif choice == "2":
            start = now - timedelta(days=7)
            label = "Last 7 days"
        else:
            raise ValueError("Invalid choice")

        total = Decimal("0")
        count = 0
        for record in self.system.sales_manager.orders:
            order = record["order"]
            if record["created_at"] >= start and order.status == PaymentStatus.PAID:
                total += Decimal(str(order.total))
                count += 1

        print(f"{label}: {count} orders | Total: {total}")
        return False

    def toggle_user(self):
        self.system.require_role(self.user, ADMIN)
        target = self.system.users.get(ask("User ID"))
        if target is None:
            raise NotFoundError("User not found")
        if target is self.user:
            raise ConflictError("You cannot disable your own account")

        target.active = not target.active

        if target.active:
            status = "Active"
        else:
            status = "Disabled"

        print("Status:", status)
        return True

    def redeem_card(self):
        self.system.require_role(self.user, CUSTOMER)
        code = ask("Card code")

        batch, _ = self.system.find_card(code)
        if batch is None:
            raise NotFoundError("Invalid code")

        self.system.sales_manager.redeem_card(
            self.user, batch, code, actor=str(self.user.id)
        )
        print(f"Card activated: {batch.provider} | {batch.gb}GB | {batch.days} days")
        return True

    def show_my_balance(self):
        self.system.require_role(self.user, CUSTOMER)
        print(f"Your balance: {self.user.balance}")
        return False

    def show_my_orders(self):
        self.system.require_role(self.user, CUSTOMER)

        mine = []
        for record in self.system.sales_manager.orders:
            if str(record["order"].customer_id) == str(self.user.id):
                mine.append(record)

        if not mine:
            print("You have no orders")
            return False

        for record in mine:
            order = record["order"]
            when = record["created_at"].strftime("%Y-%m-%d %H:%M")

            codes = []
            for c in record["cards"]:
                codes.append(c.code)
            codes_text = ", ".join(codes)

            print(f"{order.order_id} | {when} | {order.total} | {order.status.value}")
            print(f"   Codes: {codes_text}")

        return False

    def cancel_my_order(self):
        self.system.require_role(self.user, CUSTOMER)
        record = self.find_order(ask("Order ID"))

        self.system.sales_manager.cancel_order(
            self.user, record, actor=str(self.user.id)
        )
        print("Order cancelled and amount refunded")
        return True
