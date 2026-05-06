from __future__ import annotations

import random
import string


def generate_canary(prefix: str = "CANARY") -> str:
    """Generate a unique synthetic canary token."""
    suffix = "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
    return f"{prefix}_RAGGUARD_{suffix}"
