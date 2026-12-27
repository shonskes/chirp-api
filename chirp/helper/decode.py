"""
Decodes chirp's protobuf responses. The field numbers change on every /boot,
so each response has to be read with the table from the boot script before it.

Usage: python helper/decode.py recording.har
"""
import base64
import json
import re
import struct
import sys


def read_table(boot_js):
    """The boot script holds the field table (PL) and the time offset (PT)."""
    table = json.loads(re.search(r"var PL=(\{.*?\}\}),PK=", boot_js, re.S)[1])
    return table, int(re.search(r"PT=(\d+)", boot_js)[1])


def read_number(data, i):
    """Numbers are stored 7 bits per byte, a byte above 127 means there is more."""
    value = shift = 0
    while True:
        byte = data[i]
        i += 1
        value |= (byte & 127) << shift
        shift += 7
        if byte < 128:
            return value, i


def decode(data, table, offset, message):
    """message is "TA" for typeahead and "Resp" for search."""
    fields = table[message]
    # S is a list of strings, * is a list of messages
    result = {name: [] if kind == "S" or kind.endswith("*") else None for name, kind in fields.values()}
    i = 0
    while i < len(data):
        tag, i = read_number(data, i)
        wire = tag & 7
        if wire == 0:
            value, i = read_number(data, i)
        elif wire == 1:
            value, i = struct.unpack("<d", data[i:i + 8])[0], i + 8
        else:
            size, i = read_number(data, i)
            value, i = data[i:i + size], i + size
        if str(tag >> 3) not in fields:
            continue
        name, kind = fields[str(tag >> 3)]
        if kind.startswith("M:"):
            value = decode(value, table, offset, kind[2:].rstrip("*"))
        elif wire == 2:
            value = value.decode()
        elif kind == "t":  # time, stored as a signed distance from the offset
            value = (-(value + 1) // 2 if value % 2 else value // 2) + offset
        if isinstance(result[name], list):
            result[name].append(value)
        else:
            result[name] = value
    return result


if __name__ == "__main__":
    for entry in json.load(open(sys.argv[1]))["log"]["entries"]:
        request, content = entry["request"], entry["response"]["content"]
        url = request["url"]
        if entry["response"]["status"] != 200:
            continue
        if url.endswith("/boot"):
            table, offset = read_table(content["text"])
        elif "protobuf" in content["mimeType"]:
            data = base64.b64decode(content.get("text", ""))
            message = "TA" if "typeahead" in url else "Resp"
            print("\n###", url.split("/api/v1/")[1], request.get("postData", {}).get("text", ""))
            print(json.dumps(decode(data, table, offset, message), indent=2, ensure_ascii=False))
