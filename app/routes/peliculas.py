import asyncio
import json
import time
from datetime import datetime
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..cache.memoria import CACHE_TTL_MINUTES, format_expira_en, get_popular_cache, set_popular_cache
from ..cliente import get_tmdb
from ..database import SessionLocal
from ..models.busqueda import BusquedaCache

router = APIRouter(prefix="/peliculas", tags=["peliculas"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def normalize_termino(q: str) -> str:
    return q.strip().lower()


def extraer_anio(fecha: Optional[str]) -> Optional[int]:
    if not fecha:
        return None
    try:
        return int(fecha[:4])
    except (ValueError, TypeError):
        return None


def map_search_movie(movie: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": movie.get("id"),
        "titulo": movie.get("title") or movie.get("name") or "",
        "titulo_original": movie.get("original_title") or movie.get("original_name") or "",
        "anio": extraer_anio(movie.get("release_date") or movie.get("first_air_date")),
        "descripcion": movie.get("overview", ""),
        "popularidad": movie.get("popularity", 0.0),
        "puntuacion": movie.get("vote_average", 0.0),
        "votos": movie.get("vote_count", 0),
    }


def map_popular_movie(movie: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": movie.get("id"),
        "titulo": movie.get("title") or movie.get("name") or "",
        "anio": extraer_anio(movie.get("release_date") or movie.get("first_air_date")),
        "puntuacion": movie.get("vote_average", 0.0),
        "popularidad": movie.get("popularity", 0.0),
    }


@router.get("/buscar")
async def buscar_peliculas(
    q: str = Query(..., min_length=2),
    pagina: int = Query(1, ge=1, le=500),
    db: Session = Depends(get_db),
):
    termino = normalize_termino(q)
    if len(termino) < 2:
        raise HTTPException(status_code=422, detail="El término de búsqueda debe tener al menos 2 caracteres")

    cache = db.query(BusquedaCache).filter_by(termino=termino, pagina=pagina).first()
    if cache:
        expiracion = cache.creada_en.timestamp() + CACHE_TTL_MINUTES * 60
        if datetime.utcnow().timestamp() < expiracion:
            return {
                "termino": termino,
                "pagina": pagina,
                "total_paginas": cache.total_paginas,
                "total_resultados": cache.total_resultados,
                "desde_cache": True,
                "resultados": json.loads(cache.resultados),
            }

    respuesta = await get_tmdb("/search/movie", params={"query": q, "page": pagina})
    resultados = [map_search_movie(item) for item in respuesta.get("results", [])]
    total_paginas = respuesta.get("total_pages", 0)
    total_resultados = respuesta.get("total_results", 0)

    if cache:
        cache.resultados = json.dumps(resultados, ensure_ascii=False)
        cache.total_paginas = total_paginas
        cache.total_resultados = total_resultados
        cache.creada_en = datetime.utcnow()
    else:
        cache = BusquedaCache(
            termino=termino,
            pagina=pagina,
            resultados=json.dumps(resultados, ensure_ascii=False),
            total_paginas=total_paginas,
            total_resultados=total_resultados,
        )
        db.add(cache)

    db.commit()
    return {
        "termino": termino,
        "pagina": pagina,
        "total_paginas": total_paginas,
        "total_resultados": respuesta.get("total_results", 0),
        "desde_cache": False,
        "resultados": resultados,
    }


@router.get("/id/{movie_id}")
async def obtener_detalle_pelicula(movie_id: int):
    detalle, credits, similares = await asyncio.gather(
        get_tmdb(f"/movie/{movie_id}"),
        get_tmdb(f"/movie/{movie_id}/credits"),
        get_tmdb(f"/movie/{movie_id}/similar"),
    )

    director = None
    for miembro in credits.get("crew", []):
        if miembro.get("job") == "Director":
            director = miembro.get("name")
            break

    actores_principales = [actor.get("name") for actor in credits.get("cast", [])[:5] if actor.get("name")]
    peliculas_similares = [
        {
            "id": pelicula.get("id"),
            "titulo": pelicula.get("title") or pelicula.get("name") or "",
            "puntuacion": pelicula.get("vote_average", 0.0),
        }
        for pelicula in similares.get("results", [])[:5]
    ]

    return {
        "id": detalle.get("id"),
        "titulo": detalle.get("title") or detalle.get("name") or "",
        "titulo_original": detalle.get("original_title") or detalle.get("original_name") or "",
        "anio": extraer_anio(detalle.get("release_date") or detalle.get("first_air_date")),
        "duracion_min": detalle.get("runtime"),
        "puntuacion": detalle.get("vote_average", 0.0),
        "votos": detalle.get("vote_count", 0),
        "descripcion": detalle.get("overview", ""),
        "generos": [genero.get("name") for genero in detalle.get("genres", []) if genero.get("name")],
        "director": director,
        "actores_principales": actores_principales,
        "peliculas_similares": peliculas_similares,
    }


@router.get("/populares")
async def obtener_populares(pagina: int = Query(1, ge=1, le=500)):
    cache = get_popular_cache(pagina)
    if cache:
        return {
            "pagina": pagina,
            "total_paginas": cache["datos"].get("total_paginas", 0),
            "desde_cache": True,
            "expira_en": format_expira_en(cache["expira_en"]), # Pasa el float directamente
            "resultados": cache["datos"].get("resultados", []),
        }

    respuesta = await get_tmdb("/movie/popular", params={"page": pagina})
    resultados = [map_popular_movie(item) for item in respuesta.get("results", [])]
    datos_cache = {
        "total_paginas": respuesta.get("total_pages", 0),
        "resultados": resultados,
    }

    # Calculamos el tiempo de expiración una sola vez
    expira_timestamp = time.time() + CACHE_TTL_MINUTES * 60

    set_popular_cache(pagina, datos_cache)

    return {
        "pagina": pagina,
        "total_paginas": datos_cache["total_paginas"],
        "desde_cache": False,
        "expira_en": format_expira_en(expira_timestamp), # Pasa el float directamente
        "resultados": resultados,
    }

@router.get("/actor/{nombre_actor}")
async def buscar_actor(nombre_actor: str):
    persona_respuesta = await get_tmdb("/search/person", params={"query": nombre_actor})
    resultados_persona = persona_respuesta.get("results", [])
    if not resultados_persona:
        raise HTTPException(
            status_code=404,
            detail=f"Actor '{nombre_actor}' no encontrado en TMDB",
        )

    persona = resultados_persona[0]
    person_id = persona.get("id")
    actor_nombre = persona.get("name", nombre_actor)

    credits = await get_tmdb(f"/person/{person_id}/movie_credits")
    cast = [item for item in credits.get("cast", []) if item.get("id") is not None]
    total_peliculas = len(cast)
    top_10 = sorted(cast, key=lambda item: item.get("popularity", 0), reverse=True)[:10]

    peliculas_actor = [
        {
            "id": item.get("id"),
            "titulo": item.get("title") or item.get("name") or "",
            "anio": extraer_anio(item.get("release_date") or item.get("first_air_date")),
            "popularidad": item.get("popularity", 0.0),
            "puntuacion": item.get("vote_average", 0.0),
            "personaje": item.get("character"),
        }
        for item in top_10
    ]

    return {
        "actor": actor_nombre,
        "person_id": person_id,
        "total_peliculas": total_peliculas,
        "top_10": peliculas_actor,
    }
