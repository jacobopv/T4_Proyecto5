<div align="center">

# 🧾 Escáner Inteligente de Facturas y Recibos

### Digitaliza tu recibo con la **cámara web**. Comercio, fecha y total, **autocompletados**.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white&labelColor=0B1220)
![FastAPI](https://img.shields.io/badge/FastAPI-Uvicorn-009688?logo=fastapi&logoColor=white&labelColor=0B1220)
![Django](https://img.shields.io/badge/Django-5.1-092E20?logo=django&logoColor=white&labelColor=0B1220)
![EasyOCR](https://img.shields.io/badge/EasyOCR-PyTorch%20CPU-EE4C2C?logo=pytorch&logoColor=white&labelColor=0B1220)
![Pydantic](https://img.shields.io/badge/Pydantic-v2-E92063?logo=pydantic&logoColor=white&labelColor=0B1220)
![Tests](https://img.shields.io/badge/tests-90%20%2B%2029%20%2B%2014-22C55E?labelColor=0B1220)
![Vercel](https://img.shields.io/badge/Frontend-Vercel-000000?logo=vercel&logoColor=white)
![Cloudflare](https://img.shields.io/badge/Backend-Cloudflare%20Tunnel-F38020?logo=cloudflare&logoColor=white&labelColor=0B1220)

### 🌐 [**Ver la aplicación en vivo →**](https://t4-proyecto5.vercel.app/)

</div>

Aplicación web que **digitaliza facturas y tirillas de caja menor con la cámara web**: el usuario encuadra el recibo,
presiona *«Digitalizar recibo»*, el backend lo lee con **OCR (EasyOCR) + heurística de extracción** y la interfaz
muestra un formulario **autocompletado** con comercio, fecha y valor total para aprobarlo y sumarlo al reporte de gastos.

> Taller 4 · Python + ML + FastAPI · Proyecto 5 · Monorepo `frontend/` (Django → Vercel) + `backend/` (FastAPI + EasyOCR, expuesto con Cloudflare Tunnel)

---

## 🔗 Enlaces

| Recurso | URL |
|---|---|
| 🖥️ **Frontend** (Django en Vercel) | `https://t4-proyecto5.vercel.app/` |
| ⚙️ **Backend** (FastAPI + EasyOCR, Cloudflare Tunnel) | `https://ment-killing-against-cincinnati.trycloudflare.com/` |
| 📘 **Swagger / OpenAPI** | `https://ment-killing-against-cincinnati.trycloudflare.com/docs` · esquema en `https://ment-killing-against-cincinnati.trycloudflare.com/openapi.json` |

> ☁️ El backend corre en un equipo del grupo y se publica con un **túnel rápido de Cloudflare** (`cloudflared`), porque EasyOCR con PyTorch
> necesita más de los 512 MB del plan gratuito de Render. La URL del túnel es temporal: cambia cada vez que se reinicia el túnel y solo
> responde mientras el equipo está encendido. Si cambia, se actualiza `API_BASE_URL` en Vercel y se redespliega.
> La primera lectura tarda unos segundos mientras carga el modelo (indicador «Servidor listo» arriba a la derecha).

## 👥 Integrantes

| # | Integrante | Rol |
|---|---|---|
| 1 | Jacobo Paniagua | **Arquitecto Backend & FastAPI** (servidor, CORS, esquemas Pydantic, Swagger, despliegue) |
| 2 | Braian Quintero | **Especialista IA & Visión Artificial** (EasyOCR, preprocesamiento, inferencia en CPU) |
| 3 | Yeison Escobar | **Desarrollador Frontend Django** (templates, consumo de la API, Vercel) |
| 4 | Elian Mendoza | **Interfaz de Cámara & UX** (`getUserMedia`, `<canvas>`, resultados en tiempo real) |
| 5 | Andres Camilo Cordoba | **DevOps, QA & Documentación** (repositorio, 4 commits, pruebas, variables de entorno) |

## 🧱 Arquitectura

```mermaid
flowchart LR
  subgraph NAV["🌐 Navegador"]
    C["getUserMedia → video → canvas → Blob JPEG (≤1600 px)"]
    F["formulario autocompletado · reporte · CSV"]
  end
  subgraph VER["▲ Django (Vercel)"]
    D["sin base de datos<br/>templates + estáticos<br/>WhiteNoise, CSP"]
  end
  T{{"☁️ Cloudflare Tunnel<br/>trycloudflare.com (HTTPS)"}}
  subgraph LOC["⚙️ FastAPI + Uvicorn (equipo del grupo, localhost:8000)"]
    R["routers/receipts<br/>validación Pydantic"]
    X["services/extraction<br/>hilo + lock"]
    P["ai/pipeline<br/>preprocess → EasyOCR → parser"]
    M[("services/store<br/>memoria, thread-safe")]
    R --> X --> P
    R --> M
  end
  NAV -->|HTML / JS / CSS| VER
  NAV -->|"fetch (multipart / JSON) · CORS estricto"| T
  D -->|"requests · summary"| T
  T --> R
```

**💡 Decisiones clave**

- El navegador habla **directo con la API** (`fetch`) para no pasar la imagen por la función serverless de Vercel (límite de tiempo y de tamaño). Django sirve las páginas y arma el reporte consultando la API con `requests` en el servidor; si el backend está dormido, la página se degrada y el navegador reintenta.
- **OCR en CPU**: EasyOCR (`es`+`en`, cuantizado, 1 hilo de torch) con reintento de orientación (90°/270°/180°) si la confianza es baja. Un solo OCR a la vez (lock) para acotar el uso de memoria; el modelo se precarga en segundo plano al arrancar. EasyOCR + PyTorch supera los 512 MB del plan gratuito de Render (el servicio se reiniciaba al cargar el modelo), por eso el backend se ejecuta en un equipo con más RAM y se expone con Cloudflare Tunnel.
- **Extracción estructurada** con expresiones regulares y heurísticas para recibos colombianos (montos `85.400`, fechas `dd/mm/aaaa`, NIT, comercio en las primeras líneas), tolerante a los espacios que introduce el OCR (`85. 500, 0`).
- Los recibos aprobados viven **en memoria** del backend (el enunciado permite memoria/BD ligera): se pierden al reiniciar.

### 📁 Estructura del repositorio

```
.
├── backend/                     FastAPI
│   ├── app/
│   │   ├── main.py              app, CORS, lifespan (precarga del OCR), /health
│   │   ├── config.py            variables de entorno
│   │   ├── routers/receipts.py  endpoints /api/v1/receipts/*
│   │   ├── schemas/receipt.py   modelos Pydantic (contrato de Swagger)
│   │   ├── services/            extraction.py (OCR en hilo) · store.py (memoria)
│   │   └── ai/                  preprocess.py · ocr_engine.py · parser.py · pipeline.py
│   ├── scripts/                 download_models.py · try_image.py · evaluate.py · demo_api.py
│   ├── tests/                   90 pruebas (pytest)
│   ├── data/samples/            fotos de prueba + ground_truth.json
│   ├── requirements.txt · requirements-dev.txt
├── frontend/                    Django
│   ├── config/                  settings.py · urls.py · wsgi.py (expone `app` para Vercel)
│   ├── scanner/                 views.py · api_client.py · formatting.py · middleware.py
│   │   ├── static/scanner/      css/app.css · js/lib.js · js/scan.js · js/report.js
│   │   └── tests/               pruebas Django
│   ├── templates/scanner/       base.html · index.html · report.html
│   ├── tests_js/                pruebas de lib.js (Node)
│   ├── vercel.json · requirements.txt · manage.py
├── docs/                        API.md · ARCHITECTURE.md · DEPLOY.md · TESTING.md · REQUISITOS.md
└── scripts/smoke_prod.py        verificación de la app desplegada
```

## 🛠️ Tecnologías

| Capa | Tecnología |
|---|---|
| ⚙️ Backend | Python 3.12 · FastAPI · Uvicorn · Pydantic v2 · python-multipart |
| 🧠 IA / visión | EasyOCR (PyTorch CPU) · OpenCV (headless) · Pillow · NumPy · regex |
| 🖥️ Frontend | Django 5.1 · WhiteNoise · requests · HTML5 · CSS propio responsivo · JavaScript sin frameworks |
| 📷 Cámara | `navigator.mediaDevices.getUserMedia` · `<canvas>` · `canvas.toBlob` |
| 🧪 Pruebas | pytest · TestClient (httpx) · `django.test` · `node:test` |
| ☁️ Despliegue | Cloudflare Tunnel + `cloudflared` (backend) · Vercel `@vercel/python` (frontend) |

## 🔌 Endpoints

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/health` | Healthcheck |
| **`POST`** | **`/api/v1/receipts/extract`** | Imagen → `{merchant, date, total_amount, raw_text_lines, confidence}` |
| `POST` | `/api/v1/receipts` | Guarda un recibo aprobado (valida comercio, fecha no futura, total > 0) |
| **`GET`** | **`/api/v1/receipts/summary`** | Recibos validados y monto total acumulado |

Detalle, errores (400/413/415/422/500) y ejemplos en [`docs/API.md`](docs/API.md); en vivo en `/docs`.

## 🚀 Instalación y ejecución local

Requisitos: **Python 3.12** (3.13+ aún no tiene ruedas de PyTorch/NumPy compatibles), Git y, opcional, Node 18+ para las pruebas JS.

```bash
git clone <URL-DEL-REPO> && cd <REPO>
```

**1️⃣ Backend** (puerto 8000)
```bash
cd backend
py -3.12 -m venv .venv                 # Linux/macOS: python3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1           # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
python -m scripts.download_models      # descarga los pesos de EasyOCR (una sola vez, ~100 MB)
uvicorn app.main:app --reload --port 8000
```

**2️⃣ Frontend** (puerto 8001; en otra terminal)
```bash
cd frontend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:API_BASE_URL="http://localhost:8000"      # Linux/macOS: export API_BASE_URL=http://localhost:8000
python manage.py runserver 8001
```
Abrir **http://localhost:8001**. La cámara funciona en `localhost` y en cualquier página `https`.

## ⚙️ Variables de entorno

| Variable | Dónde | Por defecto | Descripción |
|---|---|---|---|
| `ALLOWED_ORIGINS` | Backend | `http://localhost:8001,http://127.0.0.1:8001` | Orígenes CORS permitidos (añadir el dominio de Vercel, sin `/` final; ej. `https://t4-proyecto5.vercel.app,http://localhost:8001`) |
| `OCR_ENGINE` | Backend | `easyocr` | `easyocr` o `rapidocr` (respaldo liviano) |
| `MAX_IMAGE_SIDE` | Backend | `1280` | Lado máximo (px) al que se reduce la imagen antes del OCR |
| `MAX_UPLOAD_MB` | Backend | `8` | Tamaño máximo de la foto |
| `WARMUP_ON_STARTUP` | Backend | `true` | Precarga el modelo al arrancar |
| `OMP_NUM_THREADS` | Backend | – | `1` en equipos con poca RAM |
| `API_BASE_URL` | Frontend | `http://localhost:8000` | URL pública del backend: la del túnel de Cloudflare (sin `/` final) |
| `DJANGO_SECRET_KEY` | Frontend | dev | **Obligatoria en Vercel** |
| `DJANGO_DEBUG` | Frontend | `False` | `True` solo en desarrollo |
| `DJANGO_ALLOWED_HOSTS` | Frontend | – | Dominios extra (los `*.vercel.app` ya están permitidos) |

## 🧪 Pruebas

```bash
# Backend (90 pruebas)
cd backend && python -m pytest -v
# Frontend: Django + JavaScript
cd frontend && python manage.py test -v 2 && node --test tests_js/lib.test.js
# App desplegada (end-to-end con una foto real)
python scripts/smoke_prod.py --frontend https://<vercel> --backend https://<url-del-tunel> --image backend/data/samples/Factura1.jpg
```

| Capa | Herramienta | Pruebas |
|---|---|:--:|
| Backend | pytest | **90** |
| Frontend Django | `manage.py test` | **29** |
| Frontend JavaScript | `node --test` | **14** |

Plan completo y lista de verificación manual en [`docs/TESTING.md`](docs/TESTING.md).
Trazabilidad contra el enunciado en [`docs/REQUISITOS.md`](docs/REQUISITOS.md).

## ☁️ Despliegue

El **frontend** está en Vercel y el **backend** corre en un equipo del grupo expuesto a internet con un túnel rápido de **Cloudflare** (sin cuenta ni tarjeta).
La guía de la alternativa con Render (limitada por memoria en el plan gratuito) está en [`docs/DEPLOY.md`](docs/DEPLOY.md).

| Servicio | Configuración |
|---|---|
| ⚙️ Backend (equipo local) | Python 3.12 · `cd backend` · venv + `pip install -r requirements.txt` · `uvicorn app.main:app --host 127.0.0.1 --port 8000` · variable `ALLOWED_ORIGINS` |
| ☁️ Cloudflare Tunnel | `cloudflared tunnel --url http://localhost:8000` → entrega una URL `https://<nombre>.trycloudflare.com` |
| ▲ Vercel | Root Directory `frontend` · Framework *Other* · usa `vercel.json` y `config/wsgi.py` · variable `API_BASE_URL` = URL del túnel |

**Levantar el backend público (3 terminales / pasos)**

```powershell
# 1) Instalar cloudflared (una sola vez)
winget install --id Cloudflare.cloudflared

# 2) Terminal A: backend con CORS hacia Vercel
cd backend
.\.venv\Scripts\Activate.ps1
$env:ALLOWED_ORIGINS = "https://t4-proyecto5.vercel.app,http://localhost:8001"
uvicorn app.main:app --host 127.0.0.1 --port 8000

# 3) Terminal B: túnel (imprime la URL pública)
cloudflared tunnel --url http://localhost:8000

# 4) Verificar
curl.exe https://ment-killing-against-cincinnati.trycloudflare.com/health
```

Después, en Vercel: **Settings → Environment Variables → `API_BASE_URL`** = URL del túnel (sin `/` final) y **Redeploy**.
Si `cloudflared` se reinicia, la URL cambia y hay que repetir este último paso. Mantener abiertas las dos terminales y el equipo sin suspenderse.

## ⚠️ Limitaciones conocidas

- Los recibos guardados no persisten si el backend se reinicia (memoria).
- La precisión del OCR depende de la foto: buena luz, recibo recto y sin arrugas. Con confianza < 60 % la interfaz pide revisar los datos.
- El backend depende de un equipo encendido y del túnel: la URL de `trycloudflare.com` es temporal, no tiene garantía de disponibilidad y cambia al reiniciar `cloudflared`.
- Render gratis (512 MB de RAM) no alcanza para EasyOCR + PyTorch: la instancia se reiniciaba al cargar el modelo. Como respaldo liviano existe `OCR_ENGINE=rapidocr`, pero el requisito del taller es EasyOCR.

## 📜 Historial de commits (hitos)

1. `feat(setup)`: estructura base de Django y FastAPI con configuración de despliegue.
2. `feat(ai-core)`: modelo preentrenado (EasyOCR) y lógica de procesamiento de imagen.
3. `feat(api)`: endpoints REST y documentación Swagger.
4. `feat(ui-cam)`: interfaz Django con captura de cámara web y consumo de la API.

<div align="center">

Hecho con ☕ para el **Taller 4 · Python + ML + FastAPI**

</div>