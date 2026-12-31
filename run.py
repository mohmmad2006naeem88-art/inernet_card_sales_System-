from decimal import Decimal
from domain.Card_Batch import Card_Batch
from domain.card import card
from domain.Customer import Customer
from domain.User import User
from Exception.User_role import UserRole
from Service.AuditLog import AuditLog
from Service.Balance_Manager import Balance_Manage
from Service.Card_System import CardSystem
from Service.Sales_Manager import SalesManager
from Storage.FileStorage import FileStorage
from UI.main import ConsoleUI
from Exception.caed_status import CardStatus


def build_system():
    storage = FileStorage("data")
    audit = AuditLog()
    balance = Balance_Manage(AuditLog=audit)
    sales = SalesManager(balance_manager=balance, AuditLog=audit)
    system = CardSystem(
        sales_manager=sales,
        balance_manager=balance,
        AuditLog=audit,
        FileStorage=storage,
    )

    admins = [
        User(id=1, name="mohmmad", phone="05994454328", role=UserRole.ADMIN),
        User(id=2, name="naeem", phone="0590000001", role=UserRole.ADMIN),
    ]
    for ad in admins:
        system.users[str(ad.id)] = ad

    customers = [
        Customer(
            id=3,
            name="Ahmad",
            phone="05675660262",
            role=UserRole.CUSTOMER,
            customer_no="CUST-3",
            balance=Decimal("100"),
        ),
        Customer(
            id=4,
            name="Ali",
            phone="0591111112",
            role=UserRole.CUSTOMER,
            customer_no="CUST-4",
            balance=Decimal("100"),
        ),
        Customer(
            id=5,
            name="Sara",
            phone="0591111113",
            role=UserRole.CUSTOMER,
            customer_no="CUST-5",
            balance=Decimal("100"),
        ),
        Customer(
            id=6,
            name="Omar",
            phone="0591111114",
            role=UserRole.CUSTOMER,
            customer_no="CUST-6",
            balance=Decimal("100"),
        ),
        Customer(
            id=7,
            name="Lina",
            phone="0591111115",
            role=UserRole.CUSTOMER,
            customer_no="CUST-7",
            balance=Decimal("100"),
        ),
    ]
    for c in customers:
        system.users[str(c.id)] = c

    batch = Card_Batch(
        batch_id="B1",
        provider="Ooredoo",
        price=Decimal("10"),
        gb=50,
        days=30,
    )
    for i in range(1, 6):
        code = f"C{i}"
        batch.cards[code] = card(
            code=code,
            pin_hash=f"hash_{i}",
            status=CardStatus.AVAILABLE,
        )

    system.batches["B1"] = batch
    return system


if __name__ == "__main__":
    sys_obj = build_system()
    sys_obj.load()
    ui = ConsoleUI(sys_obj)
    try:
        ui.main()
    finally:
        sys_obj.save()
