"""Runtime settings for Kinz Arcade. One place for env-driven decisions."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Kinz Arcade"
    database_url: str = "sqlite:///./kinz_arcade.db"
    play_jwt_secret: str = "dev-play-secret-change-me"
    play_jwt_ttl_minutes: int = 120
    service_token: str = "dev-service-token-change-me"
    teacher_webhook_url: str = ""
    teacher_service_token: str = ""
    cors_origins: str = "http://localhost:5174,http://127.0.0.1:5174"
    # Local sqlite resets on startup so the prototype schema stays current.
    # Production compose sets this false and keeps the Postgres data.
    reset_schema: bool = True
    # When true, play routes refuse anyone who did not enter from the operations desk.
    door_required: bool = False
    door_secret: str = ""
    code_ttl_days: int = 7
    max_runs_per_mission: int = 5
    # One student address. A shared school proxy must not be this bucket.
    redeem_fail_limit: int = 8
    # Whole arcade, far above one class of typos, so one address cannot
    # fill it and lock everyone else.
    redeem_fail_global_limit: int = 200
    redeem_fail_window_seconds: int = 300

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


# Published in this repo and in the local compose file. A locked deployment
# that is still using one of these is open to anyone who has read the source.
PLACEHOLDER_SECRETS = frozenset(
    {
        "dev-play-secret-change-me",
        "change-me-play",
        "dev-service-token-change-me",
        "change-me-service",
    }
)


def assert_deploy_secrets(settings: Settings) -> None:
    """Refuse to serve a door-locked arcade that is still on a published secret."""
    if not settings.door_required:
        return
    bad: list[str] = []
    if settings.play_jwt_secret.strip() in PLACEHOLDER_SECRETS:
        bad.append("PLAY_JWT_SECRET")
    if settings.service_token.strip() in PLACEHOLDER_SECRETS:
        bad.append("SERVICE_TOKEN")
    if not settings.door_secret.strip() or settings.door_secret.strip() in PLACEHOLDER_SECRETS:
        bad.append("DOOR_SECRET")
    if bad:
        names = ", ".join(bad)
        raise RuntimeError(
            "Kinz Arcade will not start while the operations door is required "
            f"and these still use a placeholder: {names}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
