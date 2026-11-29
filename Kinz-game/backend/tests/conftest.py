import os

# Must run before app.database binds the engine.
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_arcade.db")
os.environ.setdefault("PLAY_JWT_SECRET", "test-secret")
os.environ.setdefault("SERVICE_TOKEN", "test-service")
