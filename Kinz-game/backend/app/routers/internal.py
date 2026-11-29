"""Teacher-platform bridge (service token). Students never call these."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import Settings
from app.database import get_db
from app.deps import require_service_token, settings_dep
from app.modules.mission_factory import MissionFactory, MissionFactoryError
from app.schemas import CreateMissionRequest, CreateMissionResponse

router = APIRouter(prefix="/internal", tags=["internal"], dependencies=[Depends(require_service_token)])


@router.post("/missions", response_model=CreateMissionResponse)
def create_mission(
    body: CreateMissionRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(settings_dep),
):
    factory = MissionFactory(db, settings)
    try:
        mission, code = factory.create(
            focus=body.focus,
            items=[i.model_dump() for i in body.items],
            theme=body.theme,
            unit_label=body.unit_label,
            student_display_name=body.student_display_name,
            session_id=body.session_id,
            student_id=body.student_id,
            lesson_id=body.lesson_id,
            curriculum=body.curriculum,
            max_runs=body.max_runs,
            demo_code=body.demo_code,
        )
        db.commit()
    except MissionFactoryError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return CreateMissionResponse(
        mission_id=mission.id,
        code=code,
        play_url_path=f"/?code={code}",
        focus=mission.focus,
        expires_at=mission.expires_at.isoformat(),
        item_count=len((mission.content_snapshot or {}).get("items") or []),
    )
