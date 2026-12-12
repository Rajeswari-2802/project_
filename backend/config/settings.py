from pydantic_settings import BaseSettings


# Development-only fallback. Set SECRET_KEY in backend/.env for any real deployment.
_DEV_SECRET_KEY = "dev-only-change-me-suma-tex"


class Settings(BaseSettings):
    APP_NAME: str = "SUMA-TEX V2 API"
    DEBUG: bool = True
    DATABASE_URL: str = "sqlite:///./sumatex.db"

    # ---- Login tokens (JWT) ----
    # Used to sign login tokens. Anyone who knows it can forge a login,
    # so keep the real value in .env (which is not committed to Git).
    SECRET_KEY: str = _DEV_SECRET_KEY
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 8 * 60  # one work shift

    class Config:
        env_file = ".env"


settings = Settings()

if settings.SECRET_KEY == _DEV_SECRET_KEY:
    print("[settings] WARNING: using the development SECRET_KEY. "
          "Set SECRET_KEY in backend/.env before deploying.")
