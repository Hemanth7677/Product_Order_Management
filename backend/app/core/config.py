from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://orders:orders@localhost:5433/orders"
    test_database_url: str = "postgresql+asyncpg://orders:orders@localhost:5433/orders_test"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
