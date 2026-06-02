from pydantic_settings import BaseSettings, SettingsConfigDict
from src.core.config_router import OllamaRouterConfig

class Settings(BaseSettings):
    """Configuration spécifique au pipeline d'extraction Documentaire (AI/OCR)."""
    environment: str = "development"
    log_level: str = "INFO"
    
    # RabbitMQ
    rabbitmq_default_user: str = "medchain_admin"
    rabbitmq_default_pass: str = "secretpassword"
    rabbitmq_host: str = "rabbitmq"
    rabbitmq_port: int = 5672
    
    # AI & OCR
    ai_ocr_port: int = 8002
    llm_provider_url: str = OllamaRouterConfig().base_url
    llm_model_name: str = "llama3.2-vision:latest"
    ocr_language: str = "fr"

    @property
    def rabbitmq_url(self) -> str:
        """Construit dynamiquement l'URL de connexion AMQP."""
        return f"amqp://{self.rabbitmq_default_user}:{self.rabbitmq_default_pass}@{self.rabbitmq_host}:{self.rabbitmq_port}/"

    # Ignorer les variables supplémentaires présentes dans le .env global
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

settings = Settings()