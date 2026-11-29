import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import OperationalError

from app.config import assert_deploy_secrets, get_settings
from app.database import Base, engine
from app.routers import health, internal, play
from app.modules.placement import PLACEMENT_CODE
from app.seed_demo import seed_demo


def _prepare_schema(settings) -> None:
    """Wait briefly for Postgres, then create tables. Local sqlite does not wait."""
    last_error = None
    for attempt in range(30):
        try:
            if settings.reset_schema:
                Base.metadata.drop_all(bind=engine)
            Base.metadata.create_all(bind=engine)
            return
        except OperationalError as exc:
            last_error = exc
            time.sleep(1)
            if attempt == 0:
                print("[kinz-arcade] database not ready, waiting")
    raise last_error


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    assert_deploy_secrets(settings)
    # The local sqlite prototype recreates the schema. Production keeps its data.
    _prepare_schema(settings)
    try:
        code = seed_demo()
        print(f"[kinz-arcade] demo code ready: {code}")
        print(f"[kinz-arcade] placement code ready: {PLACEMENT_CODE}")
    except Exception as exc:  # pragma: no cover — boot should still succeed
        print(f"[kinz-arcade] demo seed skipped: {exc}")
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health.router)
    app.include_router(internal.router)
    app.include_router(play.public_router)
    app.include_router(play.router)
    return app


app = create_app()
