from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql://lessons:lessons@localhost:5434/lessons"
    jwt_secret: str = "change-me-in-production-use-openssl-rand"
    jwt_algorithm: str = "HS256"
    jwt_expire_hours: int = 72
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174"
    # Off unless a local demo sets SEED_DEMO_USERS=true. A new server must
    # not create the published manager, teacher, operations, and parent accounts.
    seed_demo_users: bool = False
    # Shared with the arcade stack. Empty until the deploy script writes them.
    arcade_public_url: str = ""
    arcade_door_secret: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
