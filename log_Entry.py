from datetime import datetime


class log_Entry:

    def __init__(self, action, actor, details, date=None):
        self.date = date or datetime.now()
        self.action = action
        self.actor = actor
        self.details = details
