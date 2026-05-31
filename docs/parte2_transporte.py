import httpx
from fastapi import FastAPI

transport = httpx.AsyncHTTPTransport(retries=3)

client = httpx.AsyncClient(
    base_url="https://jsonplaceholder.typicode.com",
    transport=transport,
    timeout=httpx.Timeout(connect=3.0, read=10.0, write=5.0, pool=2.0),
)

app = FastAPI()


@app.get("/posts")
async def obtener_posts():
    respuesta = await client.get("/posts")
    return respuesta.json()


@app.get("/posts/{post_id}")
async def obtener_post(post_id: int):
    respuesta = await client.get(f"/posts/{post_id}")
    return respuesta.json()
