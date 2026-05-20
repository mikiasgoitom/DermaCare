from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str
    REDIS_URL: str = "redis://redis:6379/0"
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    YOLO_WEIGHTS_PATH: str = "/app/app/ml/weights/yolo26m.pt"
    IQA_BLUR_THRESHOLD: float = 100.0
    IQA_MIN_BRIGHTNESS: int = 30
    IQA_MAX_BRIGHTNESS: int = 220
    IQA_MIN_DIMENSION: int = 224
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    class Config:
        env_file = ".env"


settings = Settings()
