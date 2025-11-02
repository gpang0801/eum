from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # Database (SQLite for local development, MariaDB for production)
    # SQLite 사용 시 별도 설정 불필요, 파일 기반 DB 자동 생성
    DATABASE_URL: str = "sqlite:///./eum_local.db"
    
    # API Keys
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    
    # App Settings
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # PolicyEngine
    POLICYENGINE_PATH: str = "./policyengine_kr"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True

settings = Settings()
