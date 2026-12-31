from Exception.User_role import UserRole


class User:
    def __init__(self, id, name, phone, role, active=True):
        self.id = id
        self.name = name
        self.phone = phone
        self.role = role
        self.active = active

    def to_line(self):

        return f"{self.id} / {self.name} / {self.phone} / {self.role.value}"

    @classmethod
    def from_line(cls, line):
        parts = []
        for part in line.strip().split("/"):
            parts.append(part.strip())

        return cls(
            id=int(parts[0]),
            name=parts[1],
            phone=parts[2],
            role=UserRole(parts[3]),
        )
