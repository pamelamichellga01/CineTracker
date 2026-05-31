import asyncio


async def obtener_posts(nombre_actor: str):
    #/search/person?query={nombre_actor}
    respuesta = await client.get("/posts")
    #/person/{person_id}/movie_credits
    respuesta = await client.get("/posts")
    
    #Filtrar los resultados por popularidad
    respuesta
    detalle, credits, similares = await asyncio.gather(
        get_tmdb(f"/movie/{movie_id}"),
        get_tmdb(f"/movie/{movie_id}/credits"),
        get_tmdb(f"/movie/{movie_id}/similar"),
    )
    return respuesta.json()
