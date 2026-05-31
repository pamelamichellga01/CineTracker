import logging
import os
from pathlib import Path

from fastapi import FastAPI

from .database import Base, engine
from .routes.peliculas import router as peliculas_router
from .cliente import init_cliente

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

app = FastAPI(title="CineTracker")
app.include_router(peliculas_router)


@app.get("/diagnostico")
def diagnostico():
    """Endpoint sencillo para verificar carga de .env y estado del cliente TMDB"""
    from pathlib import Path
    from .cliente import cliente_tmdb, TMDB_API_KEY

    env_path = Path(__file__).resolve().parents[1] / ".env"
    key = TMDB_API_KEY or ""
    masked = (key[:6] + "...") if key else "NO_ENCONTRADA"
    return {
        "env_exists": env_path.exists(),
        "tmdb_api_key": masked,
        "cliente_inicializado": cliente_tmdb is not None,
    }


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)

    # Diagnósticos en tiempo de arranque para verificar carga de .env
    env_path = Path(__file__).resolve().parents[1] / ".env"
    logging.info("Startup: comprobando .env en %s exists=%s", env_path, env_path.exists())

    tmdb_key = os.getenv("TMDB_API_KEY", "")
    masked = (tmdb_key[:6] + "...") if tmdb_key else "NO_ENCONTRADA"
    logging.info("Startup: TMDB_API_KEY=%s TMDB_BASE_URL=%s", masked, os.getenv("TMDB_BASE_URL"))

    try:
        init_cliente()
    except Exception as e:
        logging.exception("Error inicializando cliente TMDB: %s", e)
        raise
