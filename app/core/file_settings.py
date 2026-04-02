from pydantic_settings import BaseSettings, SettingsConfigDict


class FileSettings(BaseSettings):
    LOGS_DIR: str = "logs"
    DATA_FORMAT: str = "csv"

    model_config = SettingsConfigDict(env_prefix="BOT_")


file_settings = FileSettings()
