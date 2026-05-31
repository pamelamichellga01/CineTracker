# CineTracker API

Este proyecto es una API que hice usando **FastAPI**, donde la idea
principal es poder consultar información de películas usando la API de
TMDB (The Movie Database).

Además, para que todo funcione más rápido y eficiente, implementé un
sistema de caché que guarda datos tanto en memoria (RAM) como en una
base de datos SQLite.

------------------------------------------------------------------------

## ¿Cómo está organizado el proyecto?

### 1. Cliente HTTP (`app/cliente.py`)

Este módulo es el encargado de comunicarse con TMDB.

-   **init_cliente()**\
    Inicializa el cliente HTTP que se usa en toda la app.\
    La idea es no estar creando una conexión nueva cada vez, sino
    reutilizarla para mejorar el rendimiento.

-   **get_tmdb(...)**\
    Es la función que hace las consultas a TMDB.\
    Aquí pasan varias cosas importantes:

    -   Se agrega automáticamente la API Key y el idioma.
    -   Se mide cuánto tarda cada petición.
    -   Se guardan logs.
    -   Se manejan errores como timeout, conexión o respuestas tipo 401,
        404, etc.

------------------------------------------------------------------------

### 2. Caché en memoria (`app/cache/memoria.py`)

Este módulo guarda información temporal en la RAM para evitar hacer
consultas repetidas.

-   **get_popular_cache(pagina)**\
    Busca si ya existe esa información en memoria.\
    Si ya expiró, la elimina.

-   **set_popular_cache(...)**\
    Guarda datos en memoria junto con un tiempo de expiración (TTL).

-   **format_expira_en(...)**\
    Convierte el tiempo en un formato más legible para mostrarlo en las
    respuestas.

------------------------------------------------------------------------

### 3. Rutas de la API (`app/routes/peliculas.py`)

Aquí es donde están los endpoints y la lógica principal.

-   **get_db()**\
    Se encarga de abrir y cerrar la conexión a la base de datos
    correctamente.

-   **normalize_termino(q)**\
    Limpia el texto que escribe el usuario (quita espacios y lo pasa a
    minúsculas).

-   **extraer_anio(fecha)**\
    Saca el año de una fecha tipo "2026-05-29" sin que falle si viene
    vacía.

-   **map_search_movie / map_popular_movie**\
    Transforman los datos de TMDB (que vienen desordenados) a un formato
    más limpio.

------------------------------------------------------------------------

#### Endpoints principales

-   **GET /peliculas/buscar**\
    Busca películas por nombre.\
    Primero revisa en la base de datos (caché), y si no encuentra nada o
    ya expiró, consulta a TMDB.

-   **GET /peliculas/id/{movie_id}**\
    Muestra el detalle de una película (info, actores y similares).\
    Aquí usé llamadas en paralelo para que responda más rápido.

-   **GET /peliculas/populares**\
    Lista películas populares.\
    Usa caché en memoria para evitar hacer tantas consultas externas.

-   **GET /peliculas/actor/{nombre_actor}**\
    Busca un actor, obtiene su información y calcula su top 10 de
    películas.

------------------------------------------------------------------------

### 4. Base de datos (`app/models/busqueda.py`)

Aquí definí la estructura de la tabla donde guardo las búsquedas.

-   **BusquedaCache**
    -   Evita guardar búsquedas repetidas.
    -   Guarda los resultados en formato JSON.
    -   Tiene fecha de creación para controlar cuándo expira la
        información.

------------------------------------------------------------------------

### 5. Inicio del servidor (`app/main.py`)

-   **/diagnostico**\
    Permite revisar si todo está funcionando bien (configuración,
    cliente HTTP, API Key, etc.).

-   **Evento startup**\
    Cuando se levanta el servidor:

    -   Se crean las tablas en la base de datos.
    -   Se inicializa el cliente HTTP.

------------------------------------------------------------------------

## En resumen

Este proyecto busca ser rápido y eficiente al consultar información de
películas, usando: - Conexiones reutilizadas - Caché en memoria - Caché
en base de datos - Consultas en paralelo

Todo esto para mejorar los tiempos de respuesta y evitar hacer llamadas
innecesarias a la API externa.



