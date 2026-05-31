import time
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException

_cache: dict[str, tuple] = {}
TTL = 30
_client: httpx.AsyncClient | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _client
    transport = httpx.AsyncHTTPTransport(retries=3)
    _client = httpx.AsyncClient(
        base_url="https://jsonplaceholder.typicode.com",
        transport=transport,
        timeout=httpx.Timeout(connect=3.0, read=10.0, write=5.0, pool=2.0),
    )
    yield
    await _client.aclose()


app = FastAPI(lifespan=lifespan)


def get_cache(key: str):
    if key in _cache:
        datos, expira = _cache[key]
        if time.time() < expira:
            return datos
        del _cache[key]
    return None


def set_cache(key: str, datos):
    _cache[key] = (datos, time.time() + TTL)


@app.get("/posts")
async def obtener_posts():
    cached = get_cache("posts")
    if cached:
        return {"fuente": "cache", "datos": cached}
    respuesta = await _client.get("/posts")
    respuesta.raise_for_status()
    datos = respuesta.json()
    set_cache("posts", datos)
    return {"fuente": "api", "datos": datos}


@app.get("/posts/{post_id}")
async def obtener_post(post_id: int):
    key = f"post_{post_id}"
    cached = get_cache(key)
    if cached:
        return {"fuente": "cache", "datos": cached}
    respuesta = await _client.get(f"/posts/{post_id}")
    if respuesta.status_code == 404:
        raise HTTPException(status_code=404, detail="Post no encontrado")
    respuesta.raise_for_status()
    datos = respuesta.json()
    set_cache(key, datos)
    return {"fuente": "api", "datos": datos}


@app.get("/cache/estado")
async def estado_cache():
    ahora = time.time()
    return {
        "entradas": len(_cache),
        "claves": [
            {"key": k, "expira_en": round(exp - ahora, 1)}
            for k, (_, exp) in _cache.items()
        ],
    }


@app.delete("/cache")
async def limpiar_cache():
    _cache.clear()
    return {"mensaje": "cache limpiado"}
