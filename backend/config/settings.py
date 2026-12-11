from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "SUMA-TEX V2 API"
    DEBUG: bool = True
    DATABASE_URL: str = "sqlite:///./sumatex.db"

    class Config:
        env_file = ".env"


settings = Settings()