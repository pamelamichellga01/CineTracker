import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from dotenv import load_dotenv

root = Path(__file__).resolve().parents[1]
load_dotenv(root / ".env")

CACHE_TTL_MINUTES = int(os.getenv("CACHE_TTL_MINUTES", "10"))
_cache_populares: Dict[int, Dict[str, Any]] = {}


def get_popular_cache(pagina: int) -> Optional[Dict[str, Any]]:
    entrada = _cache_populares.get(pagina)
    if not entrada:
        return None

    if time.time() >= entrada["expira_en"]:
        del _cache_populares[pagina]
        return None

    return entrada


def set_popular_cache(pagina: int, datos: Dict[str, Any]) -> None:
    _cache_populares[pagina] = {
        "datos": datos,
        "expira_en": time.time() + CACHE_TTL_MINUTES * 60,
    }


# CORRECCIÓN AQUÍ: Ahora recibe el timestamp directo
def format_expira_en(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp).isoformat()
