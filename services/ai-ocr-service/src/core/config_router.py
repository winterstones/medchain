import os

class OllamaRouterConfig:
    def __init__(self):
        # Default to 'docker' if not specified
        self.env = os.getenv("OLLAMA_ENV", "docker").lower()
        
        # Route deterministically based on the flag
        if self.env == "local":
            # Routes to the bare-metal host running Ollama
            self.base_url = "http://host.docker.internal:11434"
        elif self.env == "docker":
            # Routes to the containerized Ollama within the Docker bridge network
            self.base_url = "http://ollama:11434"
        else:
            raise ValueError(f"CRITICAL: Invalid OLLAMA_ENV '{self.env}'. Must be 'local' or 'docker'.")
