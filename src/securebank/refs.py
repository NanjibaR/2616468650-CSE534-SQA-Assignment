"""Reference numbers shown on confirmation pages, e.g. TXN-20261127-7812."""
from __future__ import annotations

import random
import re
from datetime import date

PREFIXES = ("TXN", "SND", "BILL", "LOAN")
REF_RE = re.compile(r"^(TXN|SND|BILL|LOAN)-(\d{8})-(\d{4})$")


class RefGenerator:
    def __init__(self, rng: random.Random | None = None):
        self.rng = rng or random.Random()

    def make(self, prefix: str, day: date) -> str:
        if prefix not in PREFIXES:
            raise ValueError(f"unknown reference prefix: {prefix}")
        return f"{prefix}-{day:%Y%m%d}-{self.rng.randint(1000, 9999)}"


def is_valid_ref(ref: str, prefix: str | None = None) -> bool:
    m = REF_RE.match(ref or "")
    if not m:
        return False
    return prefix is None or m.group(1) == prefix


def ref_date(ref: str) -> date:
    m = REF_RE.match(ref)
    if not m:
        raise ValueError(f"not a SecureBank reference: {ref!r}")
    d = m.group(2)
    return date(int(d[:4]), int(d[4:6]), int(d[6:]))
