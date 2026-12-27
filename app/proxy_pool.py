"""
Handles the proxy logic, loads proxies from files, uses them, marks bad ones or ones on cooldown.
"""
import asyncio
import time

import httpx

from .rate_limit import RateLimiter


class Proxy:
    def __init__(self, line, per_second):
        host, port, user, password = line.split(":")
        self.client = httpx.AsyncClient(proxy=f"http://{user}:{password}@{host}:{port}")
        self.limiter = RateLimiter(per_second)

    def cooldown(self, seconds):
        self.limiter.next_at = time.monotonic() + seconds


class ProxyPool:
    def __init__(self, path, per_second):
        self.proxies = [Proxy(line, per_second) for line in open(path).read().split()]

    async def get(self):
        """Returns the first proxy that can send now, waits if they are all busy."""
        while True:
            waits = []
            for proxy in self.proxies:
                wait = proxy.limiter.wait_time()
                if wait == 0:
                    return proxy
                waits.append(wait)
            await asyncio.sleep(min(waits))
