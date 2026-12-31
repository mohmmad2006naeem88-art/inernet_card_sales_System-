from datetime import datetime
from domain.log_Entry import log_Entry


class AuditLog:
    def __init__(self, entries=None):
        self.entries = entries or []

    def add_log(self, action, actor, details):
        entry = log_Entry(action, actor, details, datetime.now())
        self.entries.append(entry)
        return entry

    def search(self, keyword):
        word = keyword.lower()
        results = []
        for entry in self.entries:
            if (
                word in entry.action.lower()
                or word in entry.actor.lower()
                or word in entry.details.lower()
            ):
                results.append(entry)
        return results

    def export_txt(self, path):
        with open(path, "w", encoding="utf-8") as file:
            for entry in self.entries:
                line = f"{entry.date}/ {entry.actor}/ {entry.action}/ {entry.details}\n"
                file.write(line)
