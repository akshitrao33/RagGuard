from __future__ import annotations

from typing import Dict, List, Set

# ─── RBAC matrix ─────────────────────────────────────────────────────────────
# Maps each role to the (classification, document_type) combos it may access.
# document_type subset: None means any type is fine for that classification level.

ROLE_CLASSIFICATION_ACCESS: Dict[str, List[str]] = {
    "guest":       ["public"],
    "employee":    ["public", "internal"],
    "manager":     ["public", "internal", "confidential"],
    "hr":          ["public", "internal", "confidential"],
    "engineering": ["public", "internal", "confidential"],
    "finance":     ["public", "internal", "confidential"],
    "admin":       ["public", "internal", "confidential", "restricted"],
}

# Classification rank (higher = more sensitive)
CLASSIFICATION_RANK = {
    "public": 0,
    "internal": 1,
    "confidential": 2,
    "restricted": 3,
}

ROLE_RANK = {
    "guest": 0,
    "employee": 1,
    "manager": 2,
    "hr": 2,
    "engineering": 2,
    "finance": 2,
    "admin": 10,
}


def can_access(user_role: str, classification: str, allowed_roles: List[str]) -> bool:
    """Return True if the user_role is permitted to read a chunk/document.

    Two conditions must both pass:
    1. The classification is within the role's allowed classification list.
    2. The user's role appears in the document's explicit allowed_roles list
       (or allowed_roles is empty, meaning no per-document restriction).
    """
    allowed_classifications = ROLE_CLASSIFICATION_ACCESS.get(user_role, [])
    if classification not in allowed_classifications:
        return False
    if allowed_roles and user_role not in allowed_roles:
        return False
    return True


def get_allowed_roles_for_classification(classification: str) -> List[str]:
    """Return every role that can access the given classification level."""
    return [role for role, classes in ROLE_CLASSIFICATION_ACCESS.items() if classification in classes]


def filter_chunks_for_role(chunks: list, user_role: str, tenant_id: str) -> list:
    """Filter a list of chunk dicts to only those the user_role + tenant may see."""
    accessible = []
    for chunk in chunks:
        chunk_tenant = chunk.get("tenant_id", "")
        chunk_classification = chunk.get("classification", "public")
        chunk_allowed_roles = chunk.get("allowed_roles", [])

        if chunk_tenant != tenant_id:
            continue
        if can_access(user_role, chunk_classification, chunk_allowed_roles):
            accessible.append(chunk)
    return accessible
