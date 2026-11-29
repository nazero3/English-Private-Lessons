"""Operations-only door into Kinz Arcade. Other roles get no ticket."""

from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException

from ..arcade_door import mint_operations_ticket
from ..config import settings
from ..deps import require_operations
from ..models import Profile

router = APIRouter(tags=["arcade"])


@router.post("/arcade/door")
def open_arcade(profile: Profile = Depends(require_operations)):
    if not settings.arcade_door_secret or not settings.arcade_public_url:
        raise HTTPException(status_code=503, detail="Arcade is not configured")
    ticket = mint_operations_ticket(str(profile.id), settings.arcade_door_secret)
    base = settings.arcade_public_url.rstrip("/")
    return {"url": f"{base}/?door={quote(ticket, safe='')}"}
