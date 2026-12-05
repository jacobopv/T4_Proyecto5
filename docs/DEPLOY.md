# Despliegue

Orden obligatorio: **1) Render (backend) → 2) Vercel (frontend) → 3) volver a Render para el CORS**.

## 1. Backend en Render

1. Render → **New → Web Service** → conecta el repo (rama `main`).
2. Configuración:

| Campo | Valor |
|---|---|
| Root Directory | `backend` |
| Runtime | Python 3 |
| Build Command | `pip install -r requirements.txt && python -m scripts.download_models` |
| Start Command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Health Check Path | `/health` |
| Plan | Free |

3. Variables de entorno: `PYTHON_VERSION=3.11.9`, `OCR_ENGINE=easyocr`, `OMP_NUM_THREADS=1`, `MAX_IMAGE_SIDE=1280`, `MAX_UPLOAD_MB=8`, `WARMUP_ON_STARTUP=true`, `ALLOWED_ORIGINS=http://localhost:8001` (se cambia en el paso 3).
4. Verifica: `https://<render>/health` → `{"status":"ok"...}` y `https://<render>/docs`.

## 2. Frontend en Vercel

1. Vercel → **Add New → Project** → importa el repo.
2. **Root Directory: `frontend`** · Framework Preset: *Other* (usa `vercel.json`).
3. Variables de entorno:

| Variable | Valor |
|---|---|
| `DJANGO_SECRET_KEY` | cadena larga aleatoria (`python -c "import secrets;print(secrets.token_urlsafe(50))"`) |
| `API_BASE_URL` | `https://<render>.onrender.com` (sin `/` final) |
| `DJANGO_DEBUG` | `False` |

4. Deploy. Abre `https://<vercel>.vercel.app/health` → `status: ok` y `api_base_url` correcto.

## 3. CORS (paso que más se olvida)

En Render → Environment → `ALLOWED_ORIGINS=https://<vercel>.vercel.app` (sin `/` final; varios separados por coma, p. ej. añade `http://localhost:8001` para seguir probando en local). Guarda: Render redespliega solo.

## 4. Verificación

```bash
python scripts/smoke_prod.py --frontend https://<vercel>.vercel.app --backend https://<render>.onrender.com --image backend/data/samples/Factura1.jpg
```
Luego abre el frontend, activa la cámara y digitaliza un recibo real. La primera petición puede tardar ~1 min (Render gratis se duerme).

## Problemas frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| «Sin conexión con el servidor» y error CORS en consola | `ALLOWED_ORIGINS` sin el dominio de Vercel, o con `/` final | Corregir y esperar el redeploy |
| `DisallowedHost` / 400 en Vercel | Dominio propio no permitido | Añadir a `DJANGO_ALLOWED_HOSTS` |
| 500 al abrir Vercel con `ImproperlyConfigured` | Falta `DJANGO_SECRET_KEY` | Definirla y redesplegar |
| El OCR devuelve 502/503 o se reinicia | Memoria (512 MB) | `OCR_ENGINE=rapidocr` (más liviano) |
| La cámara no abre | Página sin HTTPS o permiso denegado | Usar la URL `https://` de Vercel; revisar el candado del navegador |
| Reporte vacío tras un rato | El backend se reinició (memoria) | Esperado; volver a aprobar recibos |
