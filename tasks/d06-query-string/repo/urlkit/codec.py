"""Percent-encoding for application/x-www-form-urlencoded data (UTF-8)."""

from __future__ import annotations

SAFE = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~")
HEX_DIGITS = "0123456789abcdefABCDEF"


def percent_encode(text: str) -> str:
    """Encode text; spaces become '+', other unsafe bytes become %XX."""
    out = []
    for byte in text.encode("utf-8"):
        ch = chr(byte)
        if ch in SAFE:
            out.append(ch)
        elif ch == " ":
            out.append("+")
        else:
            out.append(f"%{byte:02X}")
    return "".join(out)


def percent_decode(text: str) -> str:
    """Decode %XX escapes and '+' (space). Malformed escapes are kept as-is."""
    buf = bytearray()
    i = 0
    while i < len(text):
        ch = text[i]
        hex_pair = text[i + 1:i + 3]
        if ch == "%" and len(hex_pair) == 2 and all(c in HEX_DIGITS for c in hex_pair):
            buf.append(int(hex_pair, 16))
            i += 3
            continue
        buf.extend(b" " if ch == "+" else ch.encode("utf-8"))
        i += 1
    return buf.decode("utf-8", errors="replace")
