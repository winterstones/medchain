from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    """Configuration spécifique au moteur Blockchain."""
    environment: str = "development"
    log_level: str = "INFO"
    
    # RabbitMQ
    rabbitmq_default_user: str = "medchain_admin"
    rabbitmq_default_pass: str = "secretpassword"
    rabbitmq_host: str = "rabbitmq"
    rabbitmq_port: int = 5672
    
    # Cryptographie & Blockchain
    blockchain_engine_port: int = 8001
    local_signing_key: str = "change_me_in_production"
    crypto_nonce_difficulty: int = 4

    @property
    def rabbitmq_url(self) -> str:
        """Construit dynamiquement l'URL de connexion AMQP."""
        return f"amqp://{self.rabbitmq_default_user}:{self.rabbitmq_default_pass}@{self.rabbitmq_host}:{self.rabbitmq_port}/"

    # Ignorer les variables supplémentaires présentes dans le .env global
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

settings = Settings()