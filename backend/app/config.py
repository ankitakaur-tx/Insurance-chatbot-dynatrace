from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "Insurance Client Chatbot"
    jwt_secret: str = "development-only-change-me"
    jwt_expire_minutes: int = 720
    frontend_origin: str = "http://localhost:9988"
    claude_base_url: str = "https://api.anthropic.com/v1/messages"
    claude_api_key: str = ""
    claude_model: str = "claude-sonnet-5-5"
    dt_otlp_endpoint: str = ""  # e.g. https://<env-id>.live.dynatrace.com/api/v2/otlp
    dt_api_token: str = ""  # needs the openTelemetryTrace.ingest scope
    otel_service_name: str = "insurance-chatbot-api"
    entra_tenant_id: str = ""
    entra_client_id: str = ""
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
