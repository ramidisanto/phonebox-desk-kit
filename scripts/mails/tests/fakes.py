"""Test doubles shared by several test files."""


class FakeGmail:
    """Records the calls made through service.users().messages().modify(...).execute()."""

    def __init__(self):
        self.modified = []

    def users(self):
        return self

    def messages(self):
        return self

    def modify(self, userId, id, body):
        self.modified.append((userId, id, body))
        return self

    def execute(self):
        return {}
