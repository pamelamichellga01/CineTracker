"""
Script de diagnóstico para verificar la configuración de TMDB
"""
import os
from pathlib import Path

print("=" * 80)
print("DIAGNÓSTICO DE CONFIGURACIÓN CINETRACKER")
print("=" * 80)

# 1. Verificar si .env existe
env_path = Path(__file__).resolve().parent / ".env"
print(f"\n1️⃣ Archivo .env")
print(f"   Path esperado: {env_path}")
print(f"   ¿Existe?: {env_path.exists()}")

if env_path.exists():
    print(f"   Contenido:")
    with open(env_path, "r") as f:
        for line in f:
            if "API_KEY" in line:
                parts = line.split("=")
                if len(parts) == 2:
                    key = parts[0].strip()
                    value = parts[1].strip()
                    print(f"   - {key}={value[:20]}...")
                else:
                    print(f"   - {line.strip()}")
            else:
                print(f"   - {line.strip()}")

# 2. Verificar si se carga correctamente
print(f"\n2️⃣ Carga de .env con load_dotenv()")
from dotenv import load_dotenv
load_dotenv(env_path)

api_key_env = os.getenv("TMDB_API_KEY", "NO ENCONTRADA")
api_url = os.getenv("TMDB_BASE_URL", "NO ENCONTRADA")
print(f"   TMDB_API_KEY: {api_key_env[:20]}... (longitud: {len(api_key_env)})")
print(f"   TMDB_BASE_URL: {api_url}")

# 3. Verificar como se carga en cliente.py
print(f"\n3️⃣ Simulación de carga en cliente.py")
root = Path(__file__).resolve().parents[0]  # Simular cliente.py que usa parents[1]
print(f"   root path: {root}")
load_dotenv(root / ".env")
simulated_api_key = os.getenv("TMDB_API_KEY", "")
print(f"   API Key cargada: {simulated_api_key[:20] if simulated_api_key else 'VACÍA'}...")
print(f"   ¿Está vacía?: {simulated_api_key == ''}")

# 4. Prueba directa con httpx
print(f"\n4️⃣ Prueba directa con TMDB")
import httpx
try:
    test_params = {
        "api_key": simulated_api_key,
        "query": "batman",
        "language": "es-MX"
    }
    r = httpx.get("https://api.themoviedb.org/3/search/movie", params=test_params, timeout=10)
    print(f"   Status: {r.status_code}")
    if r.status_code == 200:
        data = r.json()
        print(f"   ✅ API Key FUNCIONA!")
        print(f"   Películas encontradas: {len(data.get('results', []))}")
    elif r.status_code == 401:
        print(f"   ❌ API Key RECHAZADA por TMDB")
        print(f"   Respuesta: {r.text[:200]}")
    else:
        print(f"   ⚠️ Error {r.status_code}: {r.text[:200]}")
except Exception as e:
    print(f"   ❌ Error: {e}")

print("\n" + "=" * 80)
