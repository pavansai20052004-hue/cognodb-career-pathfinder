from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Pathfinder"
    cognodb_uri: str | None = None
    cognodb_username: str = "cognodb"
    cognodb_password: str | None = None
    cognodb_database: str = "neo4j"
    demo_mode: bool = False
    allow_demo_fallback: bool = True

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def has_database_credentials(self) -> bool:
        return bool(self.cognodb_uri and self.cognodb_password)


@lru_cache
def get_settings() -> Settings:
    return Settings()
