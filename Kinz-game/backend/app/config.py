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
    # Local boot creates the published KINZDEMO mission. Production compose
    # sets this false, which also revokes that mission if an older boot created it.
    seed_demo_mission: bool = True
    # When true, play routes refuse anyone who did not enter from the operations desk.
    door_required: bool = False
    door_secret: str = ""
    code_ttl_days: int = 7
    max_runs_per_mission: int = 5
    redeem_fail_limit: int = 8
    redeem_fail_window_seconds: int = 300

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
