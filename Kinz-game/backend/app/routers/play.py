from fastapi import APIRouter, Depends, Header, HTTPException, Request

from app.config import Settings
from app.deps import play_service, require_desk, require_play_auth, settings_dep
from app.modules.client_address import client_address
from app.modules.door import mint_desk, verify_ticket
from app.modules.play_service import PlayError, PlayService
from app.schemas import (
    AnswerEnemyRequest,
    DoorTicket,
    PlacementLevelChoice,
    PlacementUpdate,
    RedeemRequest,
    SubmitPracticeRequest,
    SubmitRunRequest,
)

public_router = APIRouter(prefix="/play", tags=["play"])
router = APIRouter(prefix="/play", tags=["play"], dependencies=[Depends(require_desk)])


def _raise(exc: PlayError) -> None:
    raise HTTPException(status_code=exc.status_code, detail={"code": exc.code, "message": exc.message})


@public_router.get("/desk")
def desk_status(
    x_arcade_door: str | None = Header(default=None),
    settings: Settings = Depends(settings_dep),
):
    """Whether this deployment is locked, and whether this browser is inside."""
    open_desk = True
    if settings.door_required:
        from app.modules.door import verify_desk

        try:
            verify_desk(x_arcade_door or "", settings.door_secret)
        except ValueError:
            open_desk = False
    return {"required": settings.door_required, "open": open_desk}


@public_router.post("/door")
def open_door(body: DoorTicket, settings: Settings = Depends(settings_dep)):
    """Trade an operations ticket for a desk token. The ticket is not stored."""
    if not settings.door_secret:
        raise HTTPException(
            status_code=503,
            detail={"code": "unconfigured", "message": "The arcade door is not configured."},
        )
    try:
        profile_id = verify_ticket(body.ticket, settings.door_secret)
    except ValueError as exc:
        raise HTTPException(
            status_code=401,
            detail={
                "code": "door",
                "message": "This arcade link has expired. Open it again from Operations.",
            },
        ) from exc
    return {"desk_token": mint_desk(profile_id, settings.door_secret)}


@router.post("/redeem")
def redeem(body: RedeemRequest, request: Request, service: PlayService = Depends(play_service)):
    ip = client_address(request)
    try:
        return service.redeem(body.code, ip)
    except PlayError as exc:
        _raise(exc)


@router.get("/state")
def state(claims: dict = Depends(require_play_auth), service: PlayService = Depends(play_service)):
    try:
        return service.state(claims["sub"], claims.get("run_id"))
    except PlayError as exc:
        _raise(exc)


@router.post("/placement/level")
def choose_placement_level(
    body: PlacementLevelChoice,
    claims: dict = Depends(require_play_auth),
    service: PlayService = Depends(play_service),
):
    run_id = claims.get("run_id")
    if not run_id:
        raise HTTPException(status_code=400, detail="No active test on token")
    try:
        return service.choose_placement_level(claims["sub"], run_id, body.level)
    except PlayError as exc:
        _raise(exc)


@router.post("/placement/next")
def continue_placement(
    claims: dict = Depends(require_play_auth),
    service: PlayService = Depends(play_service),
):
    run_id = claims.get("run_id")
    if not run_id:
        raise HTTPException(status_code=400, detail="No active test on token")
    try:
        return service.continue_placement(claims["sub"], run_id)
    except PlayError as exc:
        _raise(exc)


@router.post("/placement")
def save_placement(
    body: PlacementUpdate,
    claims: dict = Depends(require_play_auth),
    service: PlayService = Depends(play_service),
):
    run_id = claims.get("run_id")
    if not run_id:
        raise HTTPException(status_code=400, detail="No active test on token")
    try:
        return service.save_placement(
            claims["sub"],
            run_id,
            item_id=body.item_id,
            choice=body.choice,
            skipped=body.skipped,
            cursor=body.cursor,
        )
    except PlayError as exc:
        _raise(exc)


@router.post("/placement/finish")
def finish_placement(
    claims: dict = Depends(require_play_auth),
    service: PlayService = Depends(play_service),
):
    run_id = claims.get("run_id")
    if not run_id:
        raise HTTPException(status_code=400, detail="No active test on token")
    try:
        return service.finish_placement(claims["sub"], run_id)
    except PlayError as exc:
        _raise(exc)


@router.post("/answer")
def answer_enemy(
    body: AnswerEnemyRequest,
    claims: dict = Depends(require_play_auth),
    service: PlayService = Depends(play_service),
):
    run_id = claims.get("run_id")
    if not run_id:
        raise HTTPException(status_code=400, detail="No active run on token")
    try:
        return service.answer_enemy(claims["sub"], run_id, body.item_id, body.answer)
    except PlayError as exc:
        _raise(exc)


@router.post("/submit-run")
def submit_run(
    body: SubmitRunRequest,
    claims: dict = Depends(require_play_auth),
    service: PlayService = Depends(play_service),
):
    run_id = claims.get("run_id")
    if not run_id:
        raise HTTPException(status_code=400, detail="No active run on token")
    try:
        return service.submit_run(
            claims["sub"],
            run_id,
            [a.model_dump() for a in body.answers],
        )
    except PlayError as exc:
        _raise(exc)


@router.get("/practice/{practice_id}")
def get_practice(
    practice_id: str,
    claims: dict = Depends(require_play_auth),
    service: PlayService = Depends(play_service),
):
    try:
        return service.get_practice(claims["sub"], practice_id)
    except PlayError as exc:
        _raise(exc)


@router.post("/practice/{practice_id}/submit")
def submit_practice(
    practice_id: str,
    body: SubmitPracticeRequest,
    claims: dict = Depends(require_play_auth),
    service: PlayService = Depends(play_service),
):
    try:
        return service.submit_practice(
            claims["sub"],
            practice_id,
            [a.model_dump() for a in body.answers],
        )
    except PlayError as exc:
        _raise(exc)


@router.post("/restart")
def restart(claims: dict = Depends(require_play_auth), service: PlayService = Depends(play_service)):
    try:
        return service.restart(claims["sub"])
    except PlayError as exc:
        _raise(exc)
