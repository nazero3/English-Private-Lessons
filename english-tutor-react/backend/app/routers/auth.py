from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from ..auth import authenticate_parent, authenticate_user, create_access_token, profile_to_dict
from ..client_address import client_address
from ..database import get_db
from ..deps import get_current_user_id
from ..login_throttle import login_throttle
from ..models import AppRole, Profile, User
from ..phone import normalize_syrian_phone
from ..schemas import LoginRequest, ParentLoginRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["auth"])

_STAFF_LOCK = "Too many attempts. Try again later."
_PARENT_LOCK = "محاولات كثيرة. حاول بعد قليل."


def _refuse_if_locked(account: str, address: str, detail: str) -> None:
    retry = login_throttle.retry_after(account, address)
    if retry is None:
        return
    raise HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail=detail,
        headers={"Retry-After": str(retry)},
    )


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, request: Request, db: Session = Depends(get_db)):
    account = body.email.lower().strip()
    address = client_address(request)
    _refuse_if_locked(account, address, _STAFF_LOCK)
    user = authenticate_user(db, body.email, body.password)
    if not user:
        login_throttle.record_failure(account, address)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    profile = db.query(Profile).filter(Profile.id == user.id).first()
    if not profile:
        login_throttle.record_failure(account, address)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Profile not found")
    login_throttle.record_success(account)
    token = create_access_token(user.id)
    return TokenResponse(
        access_token=token,
        user={"id": str(user.id), "email": user.email, "phone": user.phone},
        profile=profile_to_dict(profile),
    )


@router.post("/parent-login", response_model=TokenResponse)
def parent_login(body: ParentLoginRequest, request: Request, db: Session = Depends(get_db)):
    try:
        phone = normalize_syrian_phone(body.phone)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    address = client_address(request)
    _refuse_if_locked(phone, address, _PARENT_LOCK)
    user = authenticate_parent(db, body.pin.strip(), phone)
    if not user:
        login_throttle.record_failure(phone, address)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="رقم الموبايل أو رمز الدخول غير صحيح")
    profile = db.query(Profile).filter(Profile.id == user.id).first()
    if not profile or profile.role != AppRole.parent:
        login_throttle.record_failure(phone, address)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="حساب الأهل غير موجود")
    login_throttle.record_success(phone)
    token = create_access_token(user.id)
    return TokenResponse(
        access_token=token,
        user={"id": str(user.id), "email": user.email, "phone": user.phone, "family_code": user.family_code},
        profile=profile_to_dict(profile),
    )


@router.get("/me")
def me(
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    profile = db.query(Profile).filter(Profile.id == user_id).first()
    if not user or not profile:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not signed in")
    return {
        "user": {"id": str(user.id), "email": user.email, "phone": user.phone, "family_code": user.family_code},
        "profile": profile_to_dict(profile),
    }


@router.post("/logout")
def logout():
    return {"ok": True}
