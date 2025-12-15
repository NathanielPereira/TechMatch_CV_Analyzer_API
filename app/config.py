import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    mongodb_host: str = os.getenv("MONGODB_HOST", "localhost")
    mongodb_port: int = int(os.getenv("MONGODB_PORT", "27017"))
    mongodb_db: str = os.getenv("MONGODB_DB", "cvanalyzer")
    
    class Config:
        env_file = ".env"


settings = Settings()

