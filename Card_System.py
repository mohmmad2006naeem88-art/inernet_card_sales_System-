from datetime import datetime
from Exception.exceptions import DuplicateError, PermissionDeniedError
from Exception.User_role import UserRole
from domain.User import User
from domain.Customer import Customer
from domain.Card_Batch import Card_Batch
from domain.card import card
from domain.log_Entry import log_Entry


class CardSystem:
    def __init__(
        self,
        sales_manager,
        balance_manager,
        AuditLog,
        FileStorage,
        users=None,
        batches=None,
    ):
        self.users = users or {}
        self.batches = batches or {}
        self.sales_manager = sales_manager
        self.balance_manager = balance_manager
        self.AuditLog = AuditLog
        self.FileStorage = FileStorage

    def register_user(self, user: User, actor="system"):
        user_id = str(user.id)
        if user_id in self.users:
            raise DuplicateError(f"User already exists: {user_id}")

        self.users[user_id] = user

        if self.AuditLog is not None:
            details = f"user_id={user_id}, role={getattr(user, 'role', 'user')}"
            self.AuditLog.add_log("USER_REGISTER", actor, details)

        return user

    def add_batch(self, batch: Card_Batch, actor="system"):
        batch_id = str(batch.bach_id)
        if batch_id in self.batches:
            raise DuplicateError(f"Batch already exists: {batch_id}")

        self.batches[batch_id] = batch

        if self.AuditLog is not None:
            details = (
                f"batch_id={batch_id}, provider={batch.provider}, price={batch.price}"
            )
            self.AuditLog.add_log("BATCH_ADD", actor, details)

        return batch

    def find_user(self, user_id):
        key = str(user_id).strip()

        if key in self.users:
            return self.users[key]

        for user in self.users.values():
            if user.role == UserRole.CUSTOMER:
                if user.customer_no == key:
                    return user

        return None

    def find_card(self, code):
        for batch in self.batches.values():
            my_card = batch.cards.get(code)
            if my_card is not None:
                return batch, my_card
        return None, None

    def require_role(self, user, allowed_roles):
        if user is None:
            raise PermissionDeniedError("User is required")

        if user.role == UserRole.CUSTOMER:
            if not user.active:
                raise PermissionDeniedError("User account is inactive")

        if user.role not in allowed_roles:
            raise PermissionDeniedError("Insufficient permissions for this action")

    def save(self, actor="system"):
        if self.AuditLog is not None:
            self.AuditLog.add_log("SYSTEM_SAVE", actor, "Saved system state")

        if self.FileStorage is None:
            return

        users_lines = []
        for user in self.users.values():
            users_lines.append(user.to_line())

        batches_lines = []
        cards_lines = []
        for batch_id, batch in self.batches.items():
            batches_lines.append(
                f"{batch_id} / {batch.provider} / {batch.price} / {batch.gb} / {batch.days} / {batch.created_at}"
            )
            for my_card in batch.cards.values():
                cards_lines.append(f"{batch_id} / {my_card.to_line()}")

        audit_lines = []
        if self.AuditLog is not None:
            for entry in self.AuditLog.entries:
                audit_lines.append(
                    f"{entry.date} / {entry.actor} / {entry.action} / {entry.details}"
                )

        data = {
            "users.txt": users_lines,
            "batches.txt": batches_lines,
            "cards.txt": cards_lines,
            "audit.txt": audit_lines,
        }
        self.FileStorage.save_all(data)

    def load(self, actor="system"):
        if self.FileStorage is None:
            return

        data = self.FileStorage.load_all()
        if not data:
            return

        for line in data.get("users.txt", []):
            parts = line.split("/")
            if parts[3].strip() == UserRole.CUSTOMER.value:
                user = Customer.from_line(line)
            else:
                user = User.from_line(line)
            self.users[str(user.id)] = user

        for line in data.get("batches.txt", []):
            parts = []
            for part in line.split("/"):
                parts.append(part.strip())

            batch_id = parts[0]
            self.batches[batch_id] = Card_Batch(
                batch_id,
                parts[1],
                parts[2],
                float(parts[3]),
                int(parts[4]),
                created_at=datetime.fromisoformat(parts[5]),
            )

        for line in data.get("cards.txt", []):
            batch_id, card_line = line.split("/", 1)
            batch = self.batches[batch_id.strip()]
            batch.add_card(card.from_line(card_line))

        if self.AuditLog is not None:
            if "audit.txt" in data:
                self.AuditLog.entries.clear()
                for line in data["audit.txt"]:
                    date, who, action, details = line.split("/", 3)
                    self.AuditLog.entries.append(
                        log_Entry(
                            action.strip(),
                            who.strip(),
                            details.strip(),
                            datetime.fromisoformat(date.strip()),
                        )
                    )
            self.AuditLog.add_log("SYSTEM_LOAD", actor, "Loaded system state")
