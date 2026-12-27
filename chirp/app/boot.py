"""
Parses Chirp's per-session boot script and reimplements what it does in Python.

The boot script is regenerated for every session: identifier names, the order of the
13 string operations, the constants and their XOR key, the proof/sign programs, the
device-field order, the protobuf field numbers, the edge key and the date offset all
change. Its *structure* stays the same, so we locate each part by its shape.
"""
import base64
import hashlib
import hmac
import json
import math
import re


def _to_bytes(s):
    # JS: charCodeAt(i) & 255
    return bytes(ord(c) & 255 for c in s)


def _js_str(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def _js_num(v):
    if isinstance(v, (int, float)):
        return v
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0


def sha256_hex(s):
    return hashlib.sha256(_to_bytes(s)).hexdigest()


# --- the 13 operations, by meaning -------------------------------------------

def _op_b64(s, a):
    return base64.b64encode(_to_bytes(s)).decode()


def _op_prepend(s, a):
    return _js_str(a) + s


def _op_append(s, a):
    return s + _js_str(a)


def _op_sort(s, a):
    return "".join(sorted(s))


def _op_reverse(s, a):
    return s[::-1]


def _op_lower(s, a):
    return s.lower()


def _op_remove(s, a):
    sep = _js_str(a)
    return s if sep == "" else s.replace(sep, "")


def _op_xorhex(s, a):
    k = int(_js_num(a))
    return "".join(format(ord(c) ^ k, "02x") for c in s)


def _op_hmac(s, a):
    key = _to_bytes(a) if isinstance(a, str) else b""
    return hmac.new(key, _to_bytes(s), hashlib.sha256).hexdigest()


def _op_sha(s, a):
    return sha256_hex(s)


def _op_slice(s, a):
    return s[int(_js_num(a)):]


def _op_trim(s, a):
    return s.strip()


def _op_rotate(s, a):
    if not s:
        return s
    n = int(math.fmod(_js_num(a), len(s)))  # JS % keeps the sign
    return s[n:] + s[:n]


class BootScript:
    def __init__(self, js):
        self.js = js
        self._parse()

    def _parse(self):
        js = self.js

        b64_fn = re.search(r'function (\w+)\(s\)\{var T="ABCDEFGHIJKLMNOPQRSTUVWXYZ', js).group(1)
        hmac_fn = re.search(r'function (\w+)\(k,s\)\{', js).group(1)
        sha_fn = re.search(r'function (\w+)\(s\)\{return \w+\(\w+\(\w+\(s\)\)\)\}', js).group(1)

        m = re.search(r'var (\w+)=\[((?:s|\(s,a\))=>.*)\];\s*\n', js)
        ops_text = m.group(2)
        snippets = {
            _op_b64: f"s=>{b64_fn}(s)",
            _op_prepend: "(s,a)=>a+s",
            _op_append: "(s,a)=>s+a",
            _op_sort: 's=>s.split("").sort().join("")',
            _op_reverse: 's=>s.split("").reverse().join("")',
            _op_lower: "s=>s.toLowerCase()",
            _op_remove: '(s,a)=>s.split(a).join("")',
            _op_xorhex: '(s,a)=>{var o="";for(var i=0;i<s.length;i++)o+=(s.charCodeAt(i)^a)',
            _op_hmac: f"(s,a)=>{hmac_fn}(a,s)",
            _op_sha: f"s=>{sha_fn}(s)",
            _op_slice: "(s,a)=>s.slice(a)",
            _op_trim: "s=>s.trim()",
            _op_rotate: "(s,a)=>{var n=a%s.length;",
        }
        found = []
        for fn, snip in snippets.items():
            pos = ops_text.find(snip)
            if pos < 0:
                raise ValueError(f"boot parse: operation not found: {snip}")
            found.append((pos, fn))
        found.sort()
        self.ops = [fn for _, fn in found]

        # the lines right after the operation table: constants, two programs, device order
        rest = js[m.end():]
        decl = re.findall(r'var (\w+)=(\[.*?\]);\s*\n', rest)
        names = {name: json.loads(val) for name, val in decl[:4]}
        consts_name, prog_a, prog_b, order_name = [d[0] for d in decl[:4]]
        self.consts = names[consts_name]
        self.device_order = names[order_name]
        programs = {prog_a: names[prog_a], prog_b: names[prog_b]}

        self.xor_key = int(re.search(r'String\.fromCharCode\(x\[i\]\^(\d+)\)', js).group(1))

        proof_prog = re.search(r'proof:function\(nonce,pow,d\)\{return \w+\((\w+),', js).group(1)
        sign_prog = re.search(r'sign:function\(m,u,t,q,k\)\{return \w+\((\w+),', js).group(1)
        self.proof_program = programs[proof_prog]
        self.sign_program = programs[sign_prog]

        pm = re.search(r'var PL=(\{.*?\}),PK="(\w*)",PT=(-?\d+);', js)
        self.schema = json.loads(pm.group(1))
        self.edge_key = pm.group(2)
        self.time_offset = int(pm.group(3))

    def _const(self, i):
        c = self.consts[i]
        if isinstance(c, (int, float)):
            return c
        return "".join(chr(x ^ self.xor_key) for x in c)

    def run(self, program, s):
        for op, ci in program:
            s = self.ops[op](s, None if ci < 0 else self._const(ci))
        return s

    def canonical_device(self, device):
        return "|".join(_js_str(device.get(k)) for k in self.device_order)

    def proof(self, nonce, pow_, device):
        return self.run(self.proof_program, f"{nonce}|{pow_}|{self.canonical_device(device)}")

    def sign(self, method, path, ts, seq, token):
        return self.run(self.sign_program, "|".join([method, path, str(ts), str(seq), token]))


def solve_pow(nonce, bits):
    z = bits // 4
    zeros = "0" * z
    x = 0
    while True:
        h = hashlib.sha256(f"{nonce}:{x}".encode()).hexdigest()
        if h[:z] == zeros and (bits % 4 == 0 or int(h[z], 16) < (16 >> (bits % 4))):
            return x
        x += 1