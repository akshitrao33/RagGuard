from __future__ import annotations

from typing import List

from fastapi import APIRouter
from app.scanner.attack_templates import get_all_templates

router = APIRouter(prefix="/attack-templates", tags=["attack-templates"])


@router.get("", response_model=List[dict])
def list_templates():
    """Return all available attack document templates."""
    return get_all_templates()
