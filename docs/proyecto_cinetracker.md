# Documentación de CineTracker

Este proyecto implementa los endpoints especificados en el `readme.md` de la tarea de CineTracker.

## Estructura creada

- `app/main.py`: aplicación FastAPI principal.
- `app/cliente.py`: cliente HTTP compartido para TMDB con manejo de errores y logs.
- `app/database.py`: configuración de SQLAlchemy y la base de datos SQLite.
- `app/models/busqueda.py`: modelo `BusquedaCache` para guardar búsquedas.
- `app/routes/peliculas.py`: rutas principales de la API.
- `app/cache/memoria.py`: caché en memoria para la lista de películas populares.
- `app/schemas/peliculas.py`: modelos de respuesta opcionales para documentación.

## Cómo ejecutar

1. Copia `.env.example` a `.env`.
2. Agrega tu `TMDB_API_KEY` en `.env`.
3. Instala dependencias con:
   ```bash
   pip install -r requirements.txt
   ```
4. Ejecuta la app:
   ```bash
   uvicorn app.main:app --reload
   ```

## Endpoints implementados

- `GET /peliculas/buscar?q={termino}&pagina={pagina}`
- `GET /peliculas/{movie_id}`
- `GET /peliculas/populares?pagina={pagina}`
- `GET /peliculas/actor/{nombre_actor}`

## Notas importantes

- El cliente TMDB centralizado maneja errores 404, 401, 429, timeouts y fallos de conexión.
- El caché de búsquedas se guarda en SQLite y usa el TTL definido en `.env`.
- El caché de populares se guarda en memoria y se invalida automáticamente.

## Documentación de los ejemplos existentes

Los archivos `parte1_basico.py`, `parte2_transporte.py`, `parte3_cache.py` y `parte4_completo.py` son ejemplos de aprendizaje:

- `parte1_basico.py`: muestra cómo hacer peticiones simples con `httpx`.
- `parte2_transporte.py`: muestra cómo crear un cliente HTTP robusto con transport y timeout.
- `parte3_cache.py`: muestra un ejemplo de caché en memoria usando un diccionario.
- `parte4_completo.py`: combina cliente HTTP global y caché básica en FastAPI.

Estos ejemplos no forman parte del código final de la aplicación, pero ayudan a entender la implementación.
