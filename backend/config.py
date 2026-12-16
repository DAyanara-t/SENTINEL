from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
ROOT = Path(__file__).resolve().parent.parent
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / '.env', extra='ignore')
    database_url: str = 'sqlite:///' + str(ROOT / 'sentinel.db')
    ai_mode: str = 'demo'
    technician_password: str = 'change-this-local-password'
    gemini_api_key: str = ''
    gemini_model: str = ''
    novamarket_mcp_url: str = 'http://localhost:8002/mcp/'
    integration_api_key: str = 'change-this-shared-integration-key'
    novamarket_sales_url: str = 'http://localhost:8002'
    novamarket_shop_url: str = 'http://localhost:8001'
settings = Settings()
