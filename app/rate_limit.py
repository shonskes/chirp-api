"""
Will implement a class RateLimiter
that will answer the question:
"Can I send now or how long do I need to wait."
"""
import time


class RateLimiter:
    def __init__(self, per_second):
        self.gap = 1 / per_second
        self.next_at = 0

    def wait_time(self):
        """0 means send now, otherwise the seconds to wait."""
        now = time.monotonic()
        if now < self.next_at:
            return self.next_at - now
        self.next_at = now + self.gap
        return 0
