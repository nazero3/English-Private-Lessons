from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import Base, engine
from app.routers import health, internal, play
from app.modules.placement import PLACEMENT_CODE
from app.seed_demo import seed_demo


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    # The local sqlite prototype recreates the schema. Production keeps its data.
    if settings.reset_schema:
        Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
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
