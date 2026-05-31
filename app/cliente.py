import logging
import os
import time
from pathlib import Path

import httpx
from dotenv import load_dotenv
from fastapi import HTTPException

# 🔹 Cargar variables de entorno desde la raíz del proyecto
root = Path(__file__).resolve().parents[1]
load_dotenv(root / ".env")

TMDB_BASE_URL = os.getenv("TMDB_BASE_URL", "https://api.themoviedb.org/3").rstrip("/")
TMDB_API_KEY = os.getenv("TMDB_API_KEY", "").strip() or None

logger = logging.getLogger("cinetracker.cliente")

# 🔹 Cliente global
cliente_tmdb: httpx.AsyncClient | None = None


def init_cliente():
    """Inicializar cliente HTTP para TMDB"""
    global cliente_tmdb

    if not TMDB_API_KEY:
        raise RuntimeError("❌ TMDB_API_KEY no está definida en el .env")

    cliente_tmdb = httpx.AsyncClient(
        base_url=TMDB_BASE_URL,
        timeout=httpx.Timeout(10.0),
    )

    logger.info("✅ Cliente TMDB inicializado correctamente")


async def get_tmdb(endpoint: str, params: dict | None = None) -> dict:
    """Realiza requests a TMDB"""
    global cliente_tmdb

    if cliente_tmdb is None:
        raise HTTPException(
            status_code=500,
            detail="Cliente TMDB no inicializado"
        )

    try:
        start = time.perf_counter()

        # 🔹 parámetros base (IMPORTANTE: api_key siempre aquí)
        query_params = {
            "api_key": TMDB_API_KEY,
            "language": "es-MX",
        }

        if params:
            query_params.update(params)

        # 🔥 DEBUG (esto te ayuda SIEMPRE)
        print("\n----- DEBUG TMDB -----")
        print("URL:", f"{TMDB_BASE_URL}{endpoint}")
        print("PARAMS:", query_params)

        # 🔹 request (endpoint SIN slash inicial)
        response = await cliente_tmdb.get(
            endpoint.lstrip("/"),
            params=query_params
        )

        print("STATUS:", response.status_code)
        print("BODY:", response.text[:200])
        print("----------------------\n")

        latency = time.perf_counter() - start

        logger.info(
            "TMDB → %s [%s] %.2fs",
            endpoint,
            response.status_code,
            latency
        )

        # 🔹 respuestas
        if response.status_code == 200:
            return response.json()

        elif response.status_code == 401:
            # Log detallado para diagnosticar por qué TMDB rechazó la clave
            try:
                logger.error("TMDB 401 response: %s", response.text)
            except Exception:
                logger.exception("TMDB 401 and failed to read body")
            raise HTTPException(
                status_code=500,
                detail="API Key inválida"
            )

        elif response.status_code == 404:
            raise HTTPException(
                status_code=404,
                detail="Recurso no encontrado"
            )

        elif response.status_code == 429:
            raise HTTPException(
                status_code=429,
                detail="Rate limit excedido"
            )

        else:
            raise HTTPException(
                status_code=502,
                detail=f"Error TMDB: {response.status_code}"
            )

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="Timeout con TMDB"
        )

    except httpx.ConnectError:
        raise HTTPException(
            status_code=503,
            detail="No se pudo conectar a TMDB"
        )