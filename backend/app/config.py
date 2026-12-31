from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str = "postgresql+psycopg://warehouse_receiving:warehouse_receiving@localhost:5432/warehouse_receiving"
    environment: str = "development"

    # Comma-separated list of origins allowed to call the API from the browser.
    # In production this should be the deployed frontend URL(s), e.g.:
    #   https://my-app.vercel.app,https://my-app-git-main-xyz.vercel.app
    cors_origins: str = "http://localhost:8080,http://localhost:3000,http://localhost:5173"

    # Erply classic API credentials. sessionKey is obtained via verifyUser and cached.
    erply_client_code: str = "552309"
    erply_username: str | None = None
    erply_password: str | None = None
    erply_base_url: str = "https://552309.erply.com/api/"
    erply_wms_base_url: str = "https://api-wms-us.erply.com/"
    erply_inv_tx_url: str = "https://api-inv-tx-us.erply.com/query"

    # Shared PIN for the admin UI. If unset, no PIN is required (not recommended).
    admin_pin: str | None = None

    # Label extractor selection (developer-side, not admin UI).
    # Supported values: "mock" (default/cheap/tests), "claude_vision" (OpenRouter).
    label_extractor: str = "mock"
    openrouter_api_key: str | None = None
    openrouter_model: str = "~anthropic/claude-sonnet-latest"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
