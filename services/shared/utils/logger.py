import logging
import json
import traceback
from datetime import datetime, timezone
from typing import Any, Dict
import contextvars

# Variable de contexte asynchrone (isolée par requête HTTP)
correlation_id_ctx: contextvars.ContextVar[str | None] = contextvars.ContextVar("correlation_id", default=None)

class JSONFormatter(logging.Formatter):
    """
    Formateur de logs structurés en JSON pour l'observabilité centralisée.
    """
    def format(self, record: logging.LogRecord) -> str:
        # Champs standards obligatoires
        log_obj: Dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
        }

        # Injection du request_id / correlation_id s'il est présent dans le dictionnaire "extra"
        if hasattr(record, "correlation_id"):
            log_obj["correlation_id"] = record.correlation_id
        else:
            # Récupération automatique via le contexte courant (Middleware)
            ctx_id = correlation_id_ctx.get()
            if ctx_id:
                log_obj["correlation_id"] = ctx_id
            
        # Gestion des exceptions (Stacktrace)
        if record.exc_info:
            log_obj["exception"] = self.formatException(record.exc_info)
            log_obj["traceback"] = "".join(traceback.format_exception(*record.exc_info))

        # Sérialisation propre en JSON
        return json.dumps(log_obj, ensure_ascii=False)

def setup_logger(name: str, level: str = "INFO") -> logging.Logger:
    """
    Initialise et retourne un logger configuré pour sortir du JSON sur stdout.
    """
    logger = logging.getLogger(name)
    
    # Éviter de dupliquer les handlers lors des rechargements (ex: uvicorn reload)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JSONFormatter())
        logger.addHandler(handler)
    
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    logger.propagate = False
    return logger