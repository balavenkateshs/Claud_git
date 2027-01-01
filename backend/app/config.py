"""Application settings, read from environment variables.

Every important setting is configurable here, so that no course name, fee,
OU or path is hard-coded in source code.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SAP_", env_file=".env", extra="ignore")

    app_name: str = "SAP Training Institute Management System"
    environment: str = "development"
    database_url: str = "postgresql+psycopg://sap:sap@localhost:5432/sap_institute"
    # Folder where the approved AD CSV is written. Admins can change it later in the UI.
    ad_outbound_path: str = "./data/ad/outbound/ready"
    ad_inbound_path: str = "./data/ad/inbound/ready"
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()
