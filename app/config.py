"""Centralized application configuration."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables."""

    app_name: str = Field(default="Drift-Aware ML Monitoring Pipeline", alias="APP_NAME")
    app_env: str = Field(default="development", alias="APP_ENV")
    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")

    database_host: str = Field(default="postgres", alias="DATABASE_HOST")
    database_port: int = Field(default=5432, alias="DATABASE_PORT")
    database_name: str = Field(default="drift_monitoring", alias="DATABASE_NAME")
    database_user: str = Field(default="postgres", alias="DATABASE_USER")
    database_password: str = Field(default="postgres", alias="DATABASE_PASSWORD")

    embedding_dim: int = Field(default=8, alias="EMBEDDING_DIM")
    ks_p_value_threshold: float = Field(default=0.05, alias="KS_P_VALUE_THRESHOLD")
    embedding_drift_threshold: float = Field(default=0.15, alias="EMBEDDING_DRIFT_THRESHOLD")
    performance_drop_threshold: float = Field(default=0.05, alias="PERFORMANCE_DROP_THRESHOLD")
    min_drift_sample_size: int = Field(default=30, alias="MIN_DRIFT_SAMPLE_SIZE")
    drift_sample_limit: int = Field(default=1000, alias="DRIFT_SAMPLE_LIMIT")
    performance_recent_window: int = Field(default=20, alias="PERFORMANCE_RECENT_WINDOW")
    performance_baseline_window: int = Field(default=50, alias="PERFORMANCE_BASELINE_WINDOW")
    model_artifact_path: str = Field(default="artifacts/retrained_model.pkl", alias="MODEL_ARTIFACT_PATH")
    reindex_on_retrain: bool = Field(default=True, alias="REINDEX_ON_RETRAIN")
    api_key: str = Field(default="change-me", alias="APP_API_KEY")
    max_retraining_workers: int = Field(default=2, alias="MAX_RETRAINING_WORKERS")
    delayed_label_recent_window: int = Field(default=20, alias="DELAYED_LABEL_RECENT_WINDOW")
    delayed_label_baseline_window: int = Field(default=50, alias="DELAYED_LABEL_BASELINE_WINDOW")
    min_feature_value: float = Field(default=-1_000_000.0, alias="MIN_FEATURE_VALUE")
    max_feature_value: float = Field(default=1_000_000.0, alias="MAX_FEATURE_VALUE")
    enable_request_audit: bool = Field(default=True, alias="ENABLE_REQUEST_AUDIT")
    enable_otel_tracing: bool = Field(default=True, alias="ENABLE_OTEL_TRACING")
    otel_service_name: str = Field(default="drift-monitoring-pipeline", alias="OTEL_SERVICE_NAME")
    otel_exporter_otlp_endpoint: str | None = Field(default=None, alias="OTEL_EXPORTER_OTLP_ENDPOINT")

    @property
    def sqlalchemy_database_uri(self) -> str:
        """Build SQLAlchemy-compatible PostgreSQL URI."""
        return (
            f"postgresql+psycopg://{self.database_user}:{self.database_password}"
            f"@{self.database_host}:{self.database_port}/{self.database_name}"
        )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        protected_namespaces=("settings_",),
    )


settings = Settings()
