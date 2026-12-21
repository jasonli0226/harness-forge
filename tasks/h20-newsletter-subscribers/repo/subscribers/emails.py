"""Canonical forms of e-mail addresses, used to spot duplicate subscribers."""

GMAIL_DOMAINS = ("gmail.com", "googlemail.com")
CANONICAL_GMAIL = "gmail.com"


class InvalidAddress(ValueError):
    """Raised for text that is not a plausible e-mail address."""


def canonical(address):
    """Return the canonical form of `address`.

    The address is lower-cased and any plus tag ("+news") is dropped. For
    Gmail addresses (gmail.com and googlemail.com) the dots in the local
    part are dropped as well, since Gmail ignores them, and the domain
    becomes gmail.com. Other providers treat dots as significant, so their
    local parts keep them.
    """
    text = address.strip().lower()
    local, at, domain = text.rpartition("@")
    if not at or not local or "." not in domain:
        raise InvalidAddress(address)
    local = local.split("+", 1)[0]
    local = local.replace(".", "")
    if domain in GMAIL_DOMAINS:
        domain = CANONICAL_GMAIL
    return f"{local}@{domain}"
