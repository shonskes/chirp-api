"""
The API logic implementation, everything that talks to chirp (requests, tokens, sessions).
"""
import os

import httpx
from dotenv import load_dotenv

from .proxy_pool import ProxyPool

load_dotenv("app/.env")
BASE_URL = os.getenv("CHIRP_BASE_URL", "https://chirp.clerix.io")
HEADERS = {"x-tester": os.environ["TESTER_KEY"]}
PROXIES_FILE = os.getenv("PROXIES_FILE", "proxy_pool.txt")

# Requests per second for each proxy. Guesses, set them from the research.
lookup_pool = ProxyPool(PROXIES_FILE, per_second=2.5)
search_pool = ProxyPool(PROXIES_FILE, per_second=1)


async def get_json(pool, path, params):
    for _ in range(3):
        proxy = await pool.get()
        try:
            response = await proxy.client.get(BASE_URL + path, params=params, headers=HEADERS)
        except httpx.TransportError:
            proxy.cooldown(30)
            continue
        if response.status_code == 429:
            proxy.cooldown(10)
            continue
        response.raise_for_status()
        return response.json()
    raise httpx.HTTPError("3 proxies in a row failed")


async def lookup(text):
    return await get_json(lookup_pool, "/TODO", {"q": text})


async def search(filters):
    return await get_json(search_pool, "/TODO", filters)
