from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    Reads config from environment variables / .env file.
    Keeping this in one place so we're not scattering os.getenv() calls
    all over the codebase.
    """

    database_url: str = "mysql+pymysql://taskuser:taskpass@localhost:3306/taskdb"
    redis_url: str = "redis://localhost:6379/0"

    secret_key: str = "change-this-to-a-random-string"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # rate limiter settings - see app/core/rate_limiter.py
    rate_limit_capacity: int = 10
    rate_limit_refill_rate: float = 1.0

    class Config:
        env_file = ".env"


settings = Settings()
