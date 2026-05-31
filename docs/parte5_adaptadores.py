import time
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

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


class CrearPostEntrada(BaseModel):
    titulo: str
    cuerpo: str
    usuario_id: int


class ReemplazarPostEntrada(BaseModel):
    titulo: str
    cuerpo: str


class ActualizarPostEntrada(BaseModel):
    titulo: str | None = None
    cuerpo: str | None = None


class PostSalida(BaseModel):
    id: int
    titulo: str
    cuerpo: str


class ConfirmacionSalida(BaseModel):
    mensaje: str
    id: int


def api_a_salida(datos: dict) -> PostSalida:
    return PostSalida(
        id=datos["id"],
        titulo=datos["title"],
        cuerpo=datos["body"],
    )


def get_cache(key: str):
    if key in _cache:
        datos, expira = _cache[key]
        if time.time() < expira:
            return datos
        del _cache[key]
    return None


def set_cache(key: str, datos):
    _cache[key] = (datos, time.time() + TTL)


@app.get("/posts/{post_id}", response_model=PostSalida)
async def obtener_post(post_id: int):
    key = f"post_{post_id}"
    cached = get_cache(key)
    if cached:
        return cached
    respuesta = await _client.get(f"/posts/{post_id}")
    if respuesta.status_code == 404:
        raise HTTPException(status_code=404, detail="Post no encontrado")
    respuesta.raise_for_status()
    salida = api_a_salida(respuesta.json())
    set_cache(key, salida)
    return salida


@app.post("/posts", response_model=PostSalida, status_code=201)
async def crear_post(entrada: CrearPostEntrada):
    payload = {
        "title": entrada.titulo,
        "body": entrada.cuerpo,
        "userId": entrada.usuario_id,
    }
    respuesta = await _client.post("/posts", json=payload)
    respuesta.raise_for_status()
    return api_a_salida(respuesta.json())


@app.put("/posts/{post_id}", response_model=PostSalida)
async def reemplazar_post(post_id: int, entrada: ReemplazarPostEntrada):
    payload = {
        "title": entrada.titulo,
        "body": entrada.cuerpo,
    }
    respuesta = await _client.put(f"/posts/{post_id}", json=payload)
    if respuesta.status_code == 404:
        raise HTTPException(status_code=404, detail="Post no encontrado")
    respuesta.raise_for_status()
    _cache.pop(f"post_{post_id}", None)
    return api_a_salida(respuesta.json())


@app.patch("/posts/{post_id}", response_model=PostSalida)
async def actualizar_post(post_id: int, entrada: ActualizarPostEntrada):
    payload = entrada.model_dump(exclude_none=True)
    payload = {
        "title": payload.get("titulo"),
        "body": payload.get("cuerpo"),
    }
    payload = {k: v for k, v in payload.items() if v is not None}
    respuesta = await _client.patch(f"/posts/{post_id}", json=payload)
    if respuesta.status_code == 404:
        raise HTTPException(status_code=404, detail="Post no encontrado")
    respuesta.raise_for_status()
    _cache.pop(f"post_{post_id}", None)
    return api_a_salida(respuesta.json())


@app.delete("/posts/{post_id}", response_model=ConfirmacionSalida)
async def eliminar_post(post_id: int):
    respuesta = await _client.delete(f"/posts/{post_id}")
    if respuesta.status_code == 404:
        raise HTTPException(status_code=404, detail="Post no encontrado")
    respuesta.raise_for_status()
    _cache.pop(f"post_{post_id}", None)
    return ConfirmacionSalida(mensaje="eliminado", id=post_id)
