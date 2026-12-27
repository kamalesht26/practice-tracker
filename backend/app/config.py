from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://app:devpassword@localhost:5432/practice_tracker"
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    dev_auth_enabled: bool = True

    entra_tenant_id: str = ""
    entra_client_id: str = ""
    entra_client_secret: str = ""
    entra_redirect_uri: str = "http://localhost:8000/api/auth/entra/callback"
    frontend_url: str = "http://localhost:5173"

    # Notifications & Reminders
    email_provider: str = "smtp"  # "smtp" (dev/Mailpit) or "graph" (Microsoft Graph)
    shared_mailbox: str = "practice-tracker@ourcompany.com"
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    reminder_days_before: str = "3,1,0"
    escalation_overdue_days: int = 3
    reminder_poll_seconds: int = 3600

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
