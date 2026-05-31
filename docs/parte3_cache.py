import time

import httpx
from fastapi import FastAPI

app = FastAPI()

_cache: dict[str, tuple] = {}
TTL = 30


async def fetch_con_cache(url: str) -> dict:
    ahora = time.time()
    if url in _cache:
        datos, expira = _cache[url]
        if ahora < expira:
            return {"fuente": "cache", "datos": datos}

    async with httpx.AsyncClient() as client:
        respuesta = await client.get(url)
        datos = respuesta.json()

    _cache[url] = (datos, ahora + TTL)
    return {"fuente": "api", "datos": datos}


@app.get("/posts/{post_id}")
async def obtener_post(post_id: int):
    url = f"https://jsonplaceholder.typicode.com/posts/{post_id}"
    return await fetch_con_cache(url)


@app.get("/cache/estado")
async def estado_cache():
    ahora = time.time()
    return {
        "entradas": len(_cache),
        "claves": [
            {"url": k, "expira_en": round(exp - ahora, 1)}
            for k, (_, exp) in _cache.items()
        ],
    }
