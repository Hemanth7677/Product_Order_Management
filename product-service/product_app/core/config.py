from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Transitional shared database; separation happens in Stage 2.
    database_url: str = "postgresql+asyncpg://orders:orders@localhost:5433/orders"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
