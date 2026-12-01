from urllib.parse import quote_plus

from dotenv import load_dotenv, find_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


def create_config():
    load_dotenv(find_dotenv(filename='/application/.env'))

    return Config()

class Config(BaseSettings):
    rabbitmq_user: str
    rabbitmq_password: str
    rabbitmq_vhost: str = "/"
    rabbitmq_host: str
    rabbitmq_port: int = 5672

    database_user: str
    database_password: str
    database_host: str
    database_port: int
    database_name: str
    database_driver: str
    database_package: str

    api_host: str
    api_port: int

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def database_dsn(self) -> URL:
        return URL.create(
            drivername=f"{self.database_driver}+{self.database_package}",
            username=self.database_user,
            password=self.database_password,
            host=self.database_host,
            port=self.database_port,
            database=self.database_name,
        )

    @property
    def rabbitmq_dsn(self) -> str:
        user = quote_plus(self.rabbitmq_user)
        password = quote_plus(self.rabbitmq_password)
        vhost = quote_plus(self.rabbitmq_vhost)
        return f"pyamqp://{user}:{password}@{self.rabbitmq_host}:{self.rabbitmq_port}/{vhost}"