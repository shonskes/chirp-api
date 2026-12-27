"""
Will implement a class RateLimiter
that will answer the question:
"Can I send now or how long do I need to wait."
"""
import time

WINDOW = 62  # a minute, plus a margin because chirp counts a request slightly later than we do


class RateLimiter:
    """Allows `limit` requests in any minute."""

    def __init__(self, limit):
        self.limit = limit
        self.sent = []
        self.blocked_until = 0

    def wait_time(self, count=1):
        """0 means send now (and counts it), otherwise the seconds to wait. `count` is how many you will send."""
        now = time.monotonic()
        self.sent = [t for t in self.sent if t > now - WINDOW]
        if now < self.blocked_until:
            return self.blocked_until - now
        too_many = len(self.sent) + count - self.limit
        if too_many > 0:
            return self.sent[too_many - 1] + WINDOW - now
        self.sent += [now] * count
        return 0

    def block(self, seconds):
        self.blocked_until = time.monotonic() + seconds
