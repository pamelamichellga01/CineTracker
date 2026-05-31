from typing import List, Optional

from pydantic import BaseModel


class BusquedaPeliculaItem(BaseModel):
    id: int
    titulo: str
    titulo_original: str
    anio: Optional[int] = None
    descripcion: str
    popularidad: float
    puntuacion: float
    votos: int


class BusquedaResponse(BaseModel):
    termino: str
    pagina: int
    total_paginas: int
    total_resultados: int
    desde_cache: bool
    resultados: List[BusquedaPeliculaItem]


class PeliculaSimilar(BaseModel):
    id: int
    titulo: str
    puntuacion: float


class PeliculaDetalleResponse(BaseModel):
    id: int
    titulo: str
    titulo_original: str
    anio: Optional[int] = None
    duracion_min: Optional[int] = None
    puntuacion: float
    votos: int
    descripcion: str
    generos: List[str]
    director: Optional[str] = None
    actores_principales: List[str]
    peliculas_similares: List[PeliculaSimilar]


class PeliculaPopularItem(BaseModel):
    id: int
    titulo: str
    anio: Optional[int] = None
    puntuacion: float
    popularidad: float


class PopularesResponse(BaseModel):
    pagina: int
    total_paginas: int
    desde_cache: bool
    expira_en: str
    resultados: List[PeliculaPopularItem]


class ActorMovieItem(BaseModel):
    id: int
    titulo: str
    anio: Optional[int] = None
    popularidad: float
    puntuacion: float
    personaje: Optional[str] = None


class ActorResponse(BaseModel):
    actor: str
    person_id: int
    total_peliculas: int
    top_10: List[ActorMovieItem]
