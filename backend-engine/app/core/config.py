from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = (
        "postgresql+psycopg://postgres:postgres@localhost:5432/backend_engine"
    )

    redis_url: str = (
        "redis://localhost:6379"
    )

    rabbitmq_url: str = (
        "amqp://guest:guest@localhost:5672/%2F"
    )

    class Config:
        env_file = ".env"


settings = Settings()