from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
ROOT = Path(__file__).resolve().parent.parent
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / '.env', extra='ignore')
    database_url: str = 'sqlite:///' + str(ROOT / 'sentinel.db')
    ai_mode: str = 'demo'
    gemini_api_key: str = ''
    gemini_model: str = ''
settings = Settings()
