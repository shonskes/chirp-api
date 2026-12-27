"""
Helper script to test various methods of communicating with chirp,
to distinguish between browser and client based rate limiting.
"""

import os
import sys

import httpx
import requests
from curl_cffi import requests as curl
from dotenv import load_dotenv

load_dotenv("app/.env")
URL = os.getenv("CHIRP_BASE_URL", "https://chirp.clerix.io") + sys.argv[1]
KEY = {"x-tester": os.environ["TESTER_KEY"]}
BROWSER = {
    **KEY,
    # paste the browser's headers from DevTools here, then delete them one by one to see which matter
    "user-agent": "Mozilla/5.0",
}

tests = {
    "requests, no headers": lambda: requests.get(URL, headers=KEY),
    "requests, browser headers": lambda: requests.get(URL, headers=BROWSER),
    "httpx http2, browser headers": lambda: httpx.Client(http2=True).get(URL, headers=BROWSER),
    "curl_cffi as chrome": lambda: curl.get(URL, headers=KEY, impersonate="chrome"),
}
for name, send in tests.items():
    response = send()
    print(f"\n{name}: {response.status_code}\n{response.text[:500]}")
