from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "javarchive"
    postgres_user: str = "javarchive"
    postgres_password: SecretStr
    admin_username: str = "admin"
    admin_password: SecretStr | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
