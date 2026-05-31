import httpx
from fastapi import FastAPI

app = FastAPI()


@app.get("/posts")
async def obtener_posts():
    async with httpx.AsyncClient() as client:
        respuesta = await client.get("https://jsonplaceholder.typicode.com/posts")
        return respuesta.json()


@app.get("/posts/{post_id}")
async def obtener_post(post_id: int):
    async with httpx.AsyncClient() as client:
        respuesta = await client.get(
            f"https://jsonplaceholder.typicode.com/posts/{post_id}"
        )
        return respuesta.json()
