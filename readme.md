# CineTracker

Vas a construir CineTracker, una API que actúa como capa inteligente sobre The Movie Database (TMDB). Tu servidor no solo retransmite datos — los enriquece, los combina de múltiples fuentes y los almacena con caché para no desperdiciar llamadas HTTP.

El énfasis de esta tarea está en cómo llamas a las APIs externas, no en la base de datos. La BD existe únicamente para soportar el caché y el historial de búsquedas.

---

## Antes de empezar

**1. Obtén tu API Key de TMDB (gratuita)**

Crea una cuenta en https://www.themoviedb.org/signup, ve a Configuración → API → Crear → Developer, completa el formulario y copia el valor de **API Key (v3 auth)**.

Las keys se activan de forma inmediata.

**2. Configura el proyecto**

Crea un archivo `.env`:

```
TMDB_API_KEY=tu_key_aqui
TMDB_BASE_URL=https://api.themoviedb.org/3
CACHE_TTL_MINUTES=10
DATABASE_URL=sqlite:///./cinetracker.db
```

**3. Dependencias**

```
fastapi
uvicorn[standard]
httpx
sqlalchemy
python-dotenv
```

**4. Familiarízate con la API de TMDB**

Antes de escribir código, abre estos endpoints en tu navegador (reemplaza `TU_KEY`):

```
https://api.themoviedb.org/3/search/movie?api_key=TU_KEY&query=inception&language=es-MX
https://api.themoviedb.org/3/movie/550?api_key=TU_KEY&language=es-MX
https://api.themoviedb.org/3/movie/550/similar?api_key=TU_KEY&language=es-MX
https://api.themoviedb.org/3/movie/550/credits?api_key=TU_KEY
https://api.themoviedb.org/3/movie/popular?api_key=TU_KEY&language=es-MX
```

Observa la estructura del JSON que devuelve cada endpoint. Entender esa estructura es el 50% del trabajo.

---

## Arquitectura del cliente HTTP

Antes de implementar cualquier endpoint, debes crear el cliente HTTP centralizado que toda la app usará.

### Lo que debes construir

```python
# app/cliente.py

import os
import httpx

TMDB_BASE_URL = os.getenv("TMDB_BASE_URL", "https://api.themoviedb.org/3")
TMDB_API_KEY  = os.getenv("TMDB_API_KEY", "")

transport = httpx.AsyncHTTPTransport()

cliente_tmdb = httpx.AsyncClient(
    base_url=TMDB_BASE_URL,
    transport=transport,
    params={"api_key": TMDB_API_KEY, "language": "es-MX"},
)
```

Investiga los atributos disponibles de `AsyncHTTPTransport` y `AsyncClient` y decide qué valores configurar para que el cliente sea robusto frente a fallos de red, timeouts y carga concurrente.

### Función base

```python
async def get_tmdb(endpoint: str, params: dict = {}) -> dict:
    # tu implementación aquí
    ...
```

Esta función debe:

- Llamar a `cliente_tmdb.get(endpoint, params=params)`
- Registrar en el log: endpoint, status code y latencia en segundos
- En error 404 → `HTTPException(404, "Recurso no encontrado en TMDB")`
- En error 401 → `HTTPException(500, "API Key de TMDB inválida o no configurada")`
- En error 429 → `HTTPException(429, "Límite de requests a TMDB superado, intenta en unos segundos")`
- En cualquier otro error HTTP → `HTTPException(502, f"Error en API externa: {status_code}")`
- En `httpx.TimeoutException` → `HTTPException(504, "TMDB no respondió a tiempo")`
- En `httpx.ConnectError` → `HTTPException(503, "No se pudo conectar a TMDB")`

---

## Sección 1 — Búsqueda de películas con caché en BD

El usuario busca películas por nombre. Tu servidor consulta TMDB, guarda los resultados en SQLite y los devuelve. Si el mismo término se buscó hace menos de `CACHE_TTL_MINUTES` minutos, devuelve los resultados guardados sin tocar la red.

### Modelo de base de datos

```python
class BusquedaCache(Base):
    __tablename__ = "busquedas_cache"

    id            = Column(Integer, primary_key=True)
    termino       = Column(String, nullable=False, index=True)
    resultados    = Column(String, nullable=False)
    total_paginas = Column(Integer, nullable=False)
    creada_en     = Column(DateTime, default=datetime.utcnow, index=True)
```

### GET /peliculas/buscar

| Parámetro | Tipo | Obligatorio | Descripción |
|---|---|---|---|
| q | string | Sí | Término de búsqueda (mínimo 2 caracteres) |
| pagina | int | No | Página. Default: 1. Rango: 1–500 |

Respuesta esperada:

```json
{
  "termino":           "inception",
  "pagina":            1,
  "total_paginas":     3,
  "total_resultados":  52,
  "desde_cache":       false,
  "resultados": [
    {
      "id":              27205,
      "titulo":          "El origen",
      "titulo_original": "Inception",
      "anio":            2010,
      "descripcion":     "Un ladrón que roba secretos corporativos...",
      "popularidad":     84.3,
      "puntuacion":      8.4,
      "votos":           35821
    }
  ]
}
```

Reglas:

- Normaliza el término antes de guardar: `q.strip().lower()`. Así `"  Inception  "` e `"inception"` usan el mismo caché.
- El caché aplica por `(termino, pagina)`.
- Si `q` tiene menos de 2 caracteres → 422 con mensaje `"El término de búsqueda debe tener al menos 2 caracteres"`.
- El campo `anio` sale de `release_date[:4]`. Si `release_date` está vacío → `null`.

Endpoint TMDB: `GET /search/movie?query={q}&page={pagina}`

---

## Sección 2 — Ficha completa con llamadas paralelas

Para mostrar la ficha completa de una película, TMDB requiere llamar a 3 endpoints distintos. Si las llamas en secuencia, tardas 3× el tiempo de una sola llamada. Si las llamas en paralelo, tardas lo que tarde la más lenta.

### GET /peliculas/{movie_id}

Respuesta esperada:

```json
{
  "id":                  27205,
  "titulo":              "El origen",
  "titulo_original":     "Inception",
  "anio":                2010,
  "duracion_min":        148,
  "puntuacion":          8.4,
  "votos":               35821,
  "descripcion":         "Un ladrón que roba secretos corporativos...",
  "generos":             ["Acción", "Ciencia ficción", "Aventura"],
  "director":            "Christopher Nolan",
  "actores_principales": ["Leonardo DiCaprio", "Joseph Gordon-Levitt", "Elliot Page"],
  "peliculas_similares": [
    { "id": 157336, "titulo": "Interestelar", "puntuacion": 8.6 }
  ]
}
```

Reglas:

- Usa `asyncio.gather` para lanzar las 3 llamadas al mismo tiempo:

```python
detalle, credits, similares = await asyncio.gather(
    get_tmdb(f"/movie/{movie_id}"),
    get_tmdb(f"/movie/{movie_id}/credits"),
    get_tmdb(f"/movie/{movie_id}/similar"),
)
```

- `director` → filtra `credits["crew"]` donde `job == "Director"`. Si hay más de uno, toma el primero.
- `actores_principales` → primeros 5 de `credits["cast"]`, campo `name`.
- `peliculas_similares` → primeros 5 de `similar["results"]`, con solo `id`, `titulo` y `puntuacion`.
- No hay caché en este endpoint. Discútelo con el profesor.
- Mide y registra el tiempo total de las 3 llamadas.

---

## Sección 3 — Populares con caché en memoria

Esta sección introduce un segundo tipo de caché: en memoria, más rápido que la base de datos para datos que cambian poco y que todos los usuarios comparten.

| | Caché en BD | Caché en memoria |
|---|---|---|
| Dónde vive | SQLite en disco | Diccionario en RAM |
| Sobrevive reinicios | Sí | No |
| Velocidad | Más lento | Más rápido |

### Implementa el caché en memoria

```python
_cache_populares: dict = {
    "datos":     None,
    "expira_en": None,
}
```

### GET /peliculas/populares

| Parámetro | Tipo | Obligatorio | Descripción |
|---|---|---|---|
| pagina | int | No | Página. Default: 1. Rango: 1–500 |

Respuesta esperada:

```json
{
  "pagina":        1,
  "total_paginas": 500,
  "desde_cache":   true,
  "expira_en":     "2025-05-28T11:35:00",
  "resultados": [
    {
      "id":          823464,
      "titulo":      "Godzilla y Kong: El nuevo Imperio",
      "anio":        2024,
      "puntuacion":  7.1,
      "popularidad": 3204.5
    }
  ]
}
```

Reglas:

- TTL tomado de `CACHE_TTL_MINUTES`.
- La clave del caché incluye la página: `_cache_populares[1]`, `_cache_populares[2]`.
- `expira_en` en la respuesta indica cuándo expirará el caché actual.

Endpoint TMDB: `GET /movie/popular?page={pagina}`

**Pregunta de reflexión obligatoria:** incluye en tu `README.md` una sección "Decisiones de diseño" donde respondas: ¿qué problema tendría el caché en memoria si la aplicación corriera con múltiples workers (`--workers 4`)? ¿Cómo lo resolverías en producción?

---

## Sección 4 — Búsqueda por actor

Dado el nombre de un actor, devuelve sus películas más conocidas. Las llamadas son secuenciales porque el resultado de una alimenta a la siguiente.

### GET /peliculas/actor/{nombre_actor}

```
Paso 1: GET /search/person?query={nombre_actor}   → obtén el person_id del primer resultado
Paso 2: GET /person/{person_id}/movie_credits     → obtén la filmografía
Paso 3: filtra por cast, ordena por popularidad, retorna top 10
```

Respuesta esperada:

```json
{
  "actor":           "Keanu Reeves",
  "person_id":       6384,
  "total_peliculas": 73,
  "top_10": [
    {
      "id":          603,
      "titulo":      "The Matrix",
      "anio":        1999,
      "popularidad": 67.4,
      "puntuacion":  8.2,
      "personaje":   "Neo"
    }
  ]
}
```

Reglas:

- Si la búsqueda no devuelve resultados → 404 `"Actor '{nombre_actor}' no encontrado en TMDB"`.
- `actor` en la respuesta es el nombre devuelto por TMDB, no el escrito por el usuario.
- `total_peliculas` es el total antes de filtrar.
- `personaje` viene de `character` en la respuesta de TMDB.

---

## Checklist de entrega

**Sección 1**

- [ ] `GET /peliculas/buscar?q=batman` devuelve `desde_cache: false` la primera vez
- [ ] La misma búsqueda dentro del TTL devuelve `desde_cache: true`
- [ ] `GET /peliculas/buscar?q=x` devuelve 422
- [ ] `?q=batman&pagina=2` tiene caché independiente de `?q=batman&pagina=1`

**Sección 2**

- [ ] `GET /peliculas/27205` devuelve director, actores y similares en un solo response
- [ ] El log muestra el tiempo total de las 3 llamadas paralelas
- [ ] `GET /peliculas/9999999` devuelve 404

**Sección 3**

- [ ] `GET /peliculas/populares` devuelve `desde_cache: false` tras arrancar el servidor
- [ ] La misma petición inmediatamente después devuelve `desde_cache: true`
- [ ] La respuesta incluye el campo `expira_en`

**Sección 4**

- [ ] `GET /peliculas/actor/keanu reeves` devuelve sus 10 películas con el personaje interpretado
- [ ] `GET /peliculas/actor/xyzinexistente` devuelve 404

**Código**

- [ ] `AsyncHTTPTransport` y `AsyncClient` configurados en `app/cliente.py`
- [ ] `get_tmdb()` maneja todos los errores HTTP listados
- [ ] El log de cada llamada incluye endpoint, status code y latencia
- [ ] `.env` no está en el repositorio

---

## Criterios de calificación

| Sección | Descripción |
|---|---|
| Cliente HTTP | AsyncHTTPTransport, AsyncClient, get_tmdb() con manejo de errores |
| Sección 1 | Búsqueda con caché en BD, normalización, paginación |
| Sección 2 | asyncio.gather para 3 llamadas paralelas, extracción de director y actores |
| Sección 3 | Caché en memoria con TTL, campo expira_en, lógica de invalidación |
| Sección 4 | Llamadas encadenadas, filtrado por cast, ordenamiento por popularidad |
| Reflexión | Pregunta de workers en README |
| **Total** | | **100** |

---

## Estructura del proyecto

```
cinetracker/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── cliente.py
│   ├── models/
│   │   ├── __init__.py
│   │   └── busqueda.py
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── peliculas.py
│   ├── routes/
│   │   ├── __init__.py
│   │   └── peliculas.py
│   └── cache/
│       ├── __init__.py
│       └── memoria.py
├── requirements.txt
├── .env
├── .env.example
├── .gitignore
└── README.md
```
