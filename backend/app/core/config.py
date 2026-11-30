"""Environment-backed application settings."""

from __future__ import annotations

from functools import lru_cache
from urllib.parse import quote_plus

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Development-template placeholders that must never be accepted in production.
_INSECURE_PASSWORD_PLACEHOLDERS = frozenset(
    {
        "change_me",
        "change_me_root",
        "password",
        "secret",
        "development_only_change_me",
    }
)


def build_database_url(
    *,
    user: str,
    password: str,
    host: str,
    port: int,
    database: str,
) -> str:
    """Single shared MySQL URL builder for SQLAlchemy, Alembic, and tests."""
    return (
        f"mysql+pymysql://{quote_plus(user)}:{quote_plus(password)}"
        f"@{host}:{port}/{database}?charset=utf8mb4"
    )


class Settings(BaseSettings):
    """Validated runtime configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = Field(default="HomeAssist", alias="APP_NAME")
    app_env: str = Field(default="development", alias="APP_ENV")
    debug: bool = Field(default=True, alias="DEBUG")
    app_timezone: str = Field(default="Asia/Kolkata", alias="APP_TIMEZONE")

    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")
    api_prefix: str = Field(default="/api/v1", alias="API_PREFIX")

    mysql_root_password: str = Field(alias="MYSQL_ROOT_PASSWORD")
    mysql_database: str = Field(alias="MYSQL_DATABASE")
    mysql_user: str = Field(alias="MYSQL_USER")
    mysql_password: str = Field(alias="MYSQL_PASSWORD")
    mysql_host: str = Field(alias="MYSQL_HOST")
    mysql_port: int = Field(alias="MYSQL_PORT")

    redis_host: str = Field(alias="REDIS_HOST")
    redis_port: int = Field(default=6379, alias="REDIS_PORT")
    redis_db: int = Field(default=0, alias="REDIS_DB")

    celery_broker_url: str = Field(alias="CELERY_BROKER_URL")
    celery_result_backend: str = Field(alias="CELERY_RESULT_BACKEND")

    cors_origins: str = Field(
        default="http://localhost:5173,http://localhost:5174,http://localhost:5175",
        alias="CORS_ORIGINS",
    )

    jwt_secret_key: str = Field(alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    access_token_expire_minutes: int = Field(
        default=15,
        alias="ACCESS_TOKEN_EXPIRE_MINUTES",
    )
    refresh_token_expire_days: int = Field(
        default=30,
        alias="REFRESH_TOKEN_EXPIRE_DAYS",
    )
    customer_portal_origin: str = Field(
        default="http://localhost:5173", alias="CUSTOMER_PORTAL_ORIGIN"
    )
    professional_portal_origin: str = Field(
        default="http://localhost:5174", alias="PROFESSIONAL_PORTAL_ORIGIN"
    )
    admin_portal_origin: str = Field(
        default="http://localhost:5175", alias="ADMIN_PORTAL_ORIGIN"
    )

    @property
    def refresh_cookie_name(self) -> str:
        """Customer refresh cookie name."""
        return "homeassist_customer_refresh"

    refresh_cookie_path: str = Field(
        default="/api/v1/auth",
        alias="REFRESH_COOKIE_PATH",
    )
    refresh_cookie_samesite: str = Field(
        default="lax",
        alias="REFRESH_COOKIE_SAMESITE",
    )

    otp_provider: str = Field(default="development", alias="OTP_PROVIDER")
    otp_hash_pepper: str = Field(alias="OTP_HASH_PEPPER")
    otp_length: int = Field(default=6, alias="OTP_LENGTH")
    otp_expiry_seconds: int = Field(default=300, alias="OTP_EXPIRY_SECONDS")
    otp_resend_cooldown_seconds: int = Field(
        default=60,
        alias="OTP_RESEND_COOLDOWN_SECONDS",
    )
    otp_max_attempts: int = Field(default=5, alias="OTP_MAX_ATTEMPTS")
    otp_rate_limit_phone_per_hour: int = Field(
        default=5,
        alias="OTP_RATE_LIMIT_PHONE_PER_HOUR",
    )
    otp_rate_limit_ip_per_hour: int = Field(
        default=20,
        alias="OTP_RATE_LIMIT_IP_PER_HOUR",
    )
    otp_verify_rate_limit_phone_per_hour: int = Field(
        default=20,
        alias="OTP_VERIFY_RATE_LIMIT_PHONE_PER_HOUR",
    )
    otp_verify_rate_limit_ip_per_hour: int = Field(
        default=60,
        alias="OTP_VERIFY_RATE_LIMIT_IP_PER_HOUR",
    )
    default_phone_region: str = Field(default="IN", alias="DEFAULT_PHONE_REGION")
    trusted_proxy_ips: str = Field(default="", alias="TRUSTED_PROXY_IPS")
    # Canonical client-IP header set by the trusted reverse proxy (Nginx).
    trusted_client_ip_header: str = Field(
        default="X-Real-IP",
        alias="TRUSTED_CLIENT_IP_HEADER",
    )

    msg91_auth_key: str = Field(default="", alias="MSG91_AUTH_KEY")
    msg91_template_id: str = Field(default="", alias="MSG91_TEMPLATE_ID")
    msg91_sender_id: str = Field(default="", alias="MSG91_SENDER_ID")
    msg91_timeout_seconds: float = Field(default=10.0, alias="MSG91_TIMEOUT_SECONDS")

    # Window where a just-rotated parent yields HTTP 409 (no token re-issue).
    refresh_concurrent_conflict_seconds: int = Field(
        default=10,
        alias="REFRESH_CONCURRENT_CONFLICT_SECONDS",
    )

    # Local catalogue media. Production shares MEDIA_ROOT via a persistent volume
    # with Nginx; set MEDIA_PUBLIC_BASE_URL to the public origin that serves
    # /media (API host in Mode B, or the Nginx edge in production).
    media_root: str = Field(default="var/media", alias="MEDIA_ROOT")
    media_url_prefix: str = Field(default="/media", alias="MEDIA_URL_PREFIX")
    media_public_base_url: str = Field(default="", alias="MEDIA_PUBLIC_BASE_URL")
    media_max_upload_bytes: int = Field(
        default=5 * 1024 * 1024,
        alias="MEDIA_MAX_UPLOAD_BYTES",
    )

    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    @field_validator("api_prefix")
    @classmethod
    def normalize_api_prefix(cls, value: str) -> str:
        prefix = value.strip()
        if not prefix.startswith("/"):
            prefix = f"/{prefix}"
        return prefix.rstrip("/") or "/api/v1"

    @field_validator(
        "mysql_root_password",
        "mysql_database",
        "mysql_user",
        "mysql_password",
        "mysql_host",
        "redis_host",
        "celery_broker_url",
        "celery_result_backend",
        "jwt_secret_key",
        "otp_hash_pepper",
        "otp_provider",
    )
    @classmethod
    def reject_blank(cls, value: str) -> str:
        if not str(value).strip():
            raise ValueError("must not be blank")
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]

    @property
    def trusted_proxy_ip_set(self) -> set[str]:
        return {
            item.strip()
            for item in self.trusted_proxy_ips.split(",")
            if item.strip()
        }

    @property
    def database_url(self) -> str:
        return build_database_url(
            user=self.mysql_user,
            password=self.mysql_password,
            host=self.mysql_host,
            port=self.mysql_port,
            database=self.mysql_database,
        )

    @property
    def redis_url(self) -> str:
        return f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}"

    @property
    def is_development(self) -> bool:
        return self.app_env.lower() == "development"

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"

    @property
    def refresh_cookie_secure(self) -> bool:
        return not self.is_development

    def validate_required(self) -> None:
        """Fail fast when mandatory configuration is missing or insecure."""
        provider = self.otp_provider.lower().strip()
        if provider == "development" and self.is_production:
            raise ValueError(
                "OTP_PROVIDER=development is not allowed when APP_ENV=production"
            )
        if provider == "stub" and self.is_production:
            raise ValueError(
                "OTP_PROVIDER=stub is not allowed when APP_ENV=production"
            )

        if provider in {"msg91", "production"}:
            if not self.msg91_auth_key.strip() or not self.msg91_template_id.strip():
                raise ValueError(
                    "MSG91_AUTH_KEY and MSG91_TEMPLATE_ID are required when "
                    "OTP_PROVIDER is msg91/production"
                )

        if self.is_production:
            if provider not in {"msg91", "production"}:
                raise ValueError(
                    "Production requires OTP_PROVIDER=msg91 (or production alias)"
                )
            insecure: list[str] = []
            checks = {
                "MYSQL_PASSWORD": self.mysql_password,
                "MYSQL_ROOT_PASSWORD": self.mysql_root_password,
                "JWT_SECRET_KEY": self.jwt_secret_key,
                "OTP_HASH_PEPPER": self.otp_hash_pepper,
                "MSG91_AUTH_KEY": self.msg91_auth_key,
            }
            for key, value in checks.items():
                if value.strip().lower() in _INSECURE_PASSWORD_PLACEHOLDERS:
                    insecure.append(key)
            if insecure:
                raise ValueError(
                    "Insecure placeholder secrets are not allowed in production: "
                    + ", ".join(insecure)
                )


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.validate_required()
    return settings
