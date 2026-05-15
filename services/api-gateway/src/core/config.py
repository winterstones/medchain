from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    """
    Gestionnaire typé des variables d'environnement.
    Lit automatiquement depuis l'environnement système (Docker) ou un fichier .env local.
    """
    environment: str = "development"
    log_level: str = "INFO"
    
    # RabbitMQ
    rabbitmq_default_user: str = "medchain_admin"
    rabbitmq_default_pass: str = "secretpassword"
    rabbitmq_host: str = "rabbitmq"
    rabbitmq_port: int = 5672

    # CORS
    backend_cors_origins: List[str] = ["http://localhost:3000", "http://localhost", "http://127.0.0.1:3000"]

    @property
    def rabbitmq_url(self) -> str:
        """Construit dynamiquement l'URL de connexion pour aio-pika."""
        return f"amqp://{self.rabbitmq_default_user}:{self.rabbitmq_default_pass}@{self.rabbitmq_host}:{self.rabbitmq_port}/"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

settings = Settings()