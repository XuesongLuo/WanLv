from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = Field(default="python-back", alias="APP_NAME")
    app_env: str = Field(default="local", alias="APP_ENV")
    app_host: str = Field(default="0.0.0.0", alias="APP_HOST")
    app_port: int = Field(default=8081, alias="APP_PORT")
    app_debug: bool = Field(default=True, alias="APP_DEBUG")
    api_prefix: str = Field(default="/api/v1", alias="API_PREFIX")

    mysql_host: str = Field(default="127.0.0.1", alias="MYSQL_HOST")
    mysql_port: int = Field(default=3306, alias="MYSQL_PORT")
    mysql_db: str = Field(default="wanlv", alias="MYSQL_DB")
    mysql_user: str = Field(default="root", alias="MYSQL_USER")
    mysql_password: str = Field(default="", alias="MYSQL_PASSWORD")
    mysql_pool_pre_ping: bool = Field(default=True, alias="MYSQL_POOL_PRE_PING")

    wanlv_schema_auto_init: bool = Field(default=True, alias="WANLV_SCHEMA_AUTO_INIT")
    wanlv_legacy_schema_path: str = Field(
        default="../wanlv-back/src/main/resources/sql/wanlv.sql",
        alias="WANLV_LEGACY_SCHEMA_PATH",
    )
    wanlv_jwt_secret: str = Field(
        default="wanlv-jwt-secret-key-change-me-at-least-32-bytes",
        alias="WANLV_JWT_SECRET",
    )
    wanlv_jwt_ttl_ms: int = Field(default=86400000, alias="WANLV_JWT_TTL_MS")
    wanlv_jwt_header_name: str = Field(default="Authorization", alias="WANLV_JWT_HEADER_NAME")
    wanlv_jwt_token_prefix: str = Field(default="Bearer", alias="WANLV_JWT_TOKEN_PREFIX")

    wanlv_internal_enabled: bool = Field(default=True, alias="WANLV_INTERNAL_ENABLED")
    wanlv_internal_token: str = Field(default="change-this-internal-token", alias="WANLV_INTERNAL_TOKEN")
    wanlv_internal_header_name: str = Field(default="X-Internal-Token", alias="WANLV_INTERNAL_HEADER_NAME")

    wanlv_agent_base_url: str = Field(default="http://127.0.0.1:8000", alias="WANLV_AGENT_BASE_URL")
    wanlv_agent_connect_timeout_ms: int = Field(default=600000, alias="WANLV_AGENT_CONNECT_TIMEOUT_MS")
    wanlv_agent_read_timeout_ms: int = Field(default=600000, alias="WANLV_AGENT_READ_TIMEOUT_MS")
    wanlv_agent_default_tenant_id: str = Field(default="wanlv", alias="WANLV_AGENT_DEFAULT_TENANT_ID")
    wanlv_agent_default_app_code: str = Field(default="wanlv-system", alias="WANLV_AGENT_DEFAULT_APP_CODE")
    wanlv_agent_default_assistant_code: str = Field(
        default="wanlv-travel-assistant",
        alias="WANLV_AGENT_DEFAULT_ASSISTANT_CODE",
    )
    wanlv_agent_default_channel: str = Field(default="backend", alias="WANLV_AGENT_DEFAULT_CHANNEL")
    wanlv_knowledge_dir: str = Field(default="knowledge-data", alias="WANLV_KNOWLEDGE_DIR")
    wanlv_knowledge_allowed_types: str = Field(default="txt,md", alias="WANLV_KNOWLEDGE_ALLOWED_TYPES")

    @property
    def database_url(self) -> str:
        return (
            f"mysql+pymysql://{self.mysql_user}:{self.mysql_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_db}?charset=utf8mb4"
        )


settings = Settings()
