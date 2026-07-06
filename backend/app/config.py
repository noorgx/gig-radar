from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_host: str = "127.0.0.1"
    app_port: int = 8600

    database_url: str = f"sqlite:///{BASE_DIR / 'data' / 'upwork.db'}"

    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    frontend_url: str = "http://localhost:5173"

    # Upwork provider
    upwork_mock: bool = True
    upwork_client_id: str = ""
    upwork_client_secret: str = ""
    upwork_redirect_uri: str = "http://127.0.0.1:8600/api/auth/callback"
    upwork_authorize_url: str = "https://www.upwork.com/ab/account-security/oauth2/authorize"
    upwork_token_url: str = "https://www.upwork.com/api/v3/oauth2/token"
    upwork_graphql_url: str = "https://api.upwork.com/graphql"

    fixtures_dir: str = str(BASE_DIR / "app" / "upwork" / "fixtures")
    default_rules_path: str = str(BASE_DIR / "app" / "default_rules.json")
    default_search_name: str = "All jobs"
    default_search_query: str = ""

    jobs_page_size: int = 50
    sync_stale_minutes: int = 10


settings = Settings()
