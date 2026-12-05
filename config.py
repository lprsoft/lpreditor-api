from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    db_name: str = "utilisateurs.db"
    upload_dir: str = "images_utilisateurs"
    base_url: str = "http://127.0.0.1:8000"

    model_config = SettingsConfigDict(env_file=".env")

settings = Settings()
