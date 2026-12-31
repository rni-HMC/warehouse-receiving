from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str = "postgresql+psycopg://warehouse_receiving:warehouse_receiving@localhost:5432/warehouse_receiving"
    environment: str = "development"

    # Comma-separated list of origins allowed to call the API from the browser.
    # In production this should be the deployed frontend URL(s), e.g.:
    #   https://my-app.vercel.app,https://my-app-git-main-xyz.vercel.app
    cors_origins: str = "http://localhost:8080,http://localhost:3000,http://localhost:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
