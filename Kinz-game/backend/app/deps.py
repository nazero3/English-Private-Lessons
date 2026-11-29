import hmac

from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database import get_db
from app.modules.play_service import PlayError, PlayService


def settings_dep() -> Settings:
    return get_settings()


def require_service_token(
    authorization: str | None = Header(default=None),
    x_service_token: str | None = Header(default=None),
    settings: Settings = Depends(settings_dep),
) -> None:
    token = x_service_token
    if not token and authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()
    expected = settings.service_token
    if (
        not token
        or not expected
        or len(token) > 256
        or not hmac.compare_digest(token, expected)
    ):
        raise HTTPException(status_code=401, detail="Invalid service token")


def play_service(
    db: Session = Depends(get_db),
    settings: Settings = Depends(settings_dep),
) -> PlayService:
    return PlayService(db, settings)


def require_desk(
    x_arcade_door: str | None = Header(default=None),
    settings: Settings = Depends(settings_dep),
) -> None:
    """No-op unless this deployment only opens from the operations desk."""
    if not settings.door_required:
        return
    from app.modules.door import verify_desk

    try:
        verify_desk(x_arcade_door or "", settings.door_secret)
    except ValueError as exc:
        raise HTTPException(
            status_code=401,
            detail={
                "code": "door",
                "message": "Open Kinz Arcade from the operations desk.",
            },
        ) from exc


def require_play_auth(
    authorization: str | None = Header(default=None),
    service: PlayService = Depends(play_service),
) -> dict:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Play token required")
    token = authorization.split(" ", 1)[1].strip()
    try:
        return service.decode_play_token(token)
    except PlayError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
