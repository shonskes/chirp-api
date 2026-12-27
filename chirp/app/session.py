
import time

from app.boot import BootScript, solve_pow

# Captured from a real browser. Reused for every session; see research_notes.md for the tradeoff.
DEVICE = {
    "platform": "Linux x86_64", "hw": 8, "mem": 0, "sw": 2560, "sh": 1440, "dpr": 1,
    "tz": -120, "lang": "en-US",
    "canvas": "9be53c872fc5326c371f9418494ba4f5a3f73456a6cc02cc0cb5b3cb757a40df",
    "webgl": "llvmpipe, or similar",
    "fonts": "0d6744509c77e623f17f53952b5840d6ab32e114f0919049449f510f54883244",
    "touch": 0,
}

RENEW_MARGIN = 20  # seconds; the website renews 20 s before the validation expires


class Session:
    def __init__(self, token, seq, boot_js):
        self.token = token
        self.seq = seq  # goes up by one before every signed request (JS: ++seq)
        self.boot = BootScript(boot_js)
        self.valid_until = 0.0

    def is_valid(self):
        return time.monotonic() < self.valid_until - RENEW_MARGIN

    def signed_headers(self, method, path):
        """`path` must be exactly what is requested, query string included."""
        self.seq += 1
        ts = str(int(time.time() * 1000))
        headers = {
            "x-session": self.token,
            "x-ts": ts,
            "x-seq": str(self.seq),
            "x-sig": self.boot.sign(method, path, ts, self.seq, self.token),
        }
        if self.boot.edge_key:
            headers["x-edge-key"] = self.boot.edge_key
        return headers


async def open_session(client, old=None):
    """Keeps the old token when there is one, because cursors only work with the token they came from."""
    if old:
        token, seq = old.token, old.seq
    else:
        response = await client.post("/api/v1/session")
        response.raise_for_status()
        token, seq = response.json()["token"], 0
    boot = await client.get("/api/v1/boot", headers={"x-session": token})
    if boot.status_code == 401 and old:
        return await open_session(client)
    boot.raise_for_status()
    session = Session(token, seq, boot.text)
    await validate(client, session)
    return session


async def validate(client, session):
    response = await client.get("/api/v1/challenge", headers={"x-session": session.token})
    response.raise_for_status()
    challenge = response.json()
    nonce, bits = challenge["nonce"], challenge["bits"]

    pow_ = solve_pow(nonce, bits)
    proof = session.boot.proof(nonce, pow_, DEVICE)

    path = "/api/v1/validate"
    response = await client.post(
        path,
        json={"nonce": nonce, "pow": pow_, "proof": proof, "device": DEVICE},
        headers=session.signed_headers("POST", path),
    )
    response.raise_for_status()
    session.valid_until = time.monotonic() + response.json()["ttlMs"] / 1000
