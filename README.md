<div align="center">

# 🧾 Escáner Inteligente de Facturas y Recibos

### Digitaliza tu recibo con la **cámara web**. Comercio, fecha y total, **autocompletados**.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white&labelColor=0B1220)
![FastAPI](https://img.shields.io/badge/FastAPI-Uvicorn-009688?logo=fastapi&logoColor=white&labelColor=0B1220)
![Django](https://img.shields.io/badge/Django-5.1-092E20?logo=django&logoColor=white&labelColor=0B1220)
![EasyOCR](https://img.shields.io/badge/EasyOCR-PyTorch%20CPU-EE4C2C?logo=pytorch&logoColor=white&labelColor=0B1220)
![Pydantic](https://img.shields.io/badge/Pydantic-v2-E92063?logo=pydantic&logoColor=white&labelColor=0B1220)
![Tests](https://img.shields.io/badge/tests-85%20%2B%2029%20%2B%2014-22C55E?labelColor=0B1220)
![Vercel](https://img.shields.io/badge/Frontend-Vercel-000000?logo=vercel&logoColor=white)
![Render](https://img.shields.io/badge/Backend-Render-46E3B7?logo=render&logoColor=white&labelColor=0B1220)

![Escáner de Recibos](docs/escanear.png)

### 🌐 [**Ver la aplicación en vivo →**](https://t4-proyecto5.onrender.com)(https://t4-proyecto5.vercel.app/)
=======
### 🌐 [**Ver la aplicación en vivo →**](https://<tu-proyecto>.vercel.app)


</div>

Aplicación web que **digitaliza facturas y tirillas de caja menor con la cámara web**: el usuario encuadra el recibo,
presiona *«Digitalizar recibo»*, el backend lo lee con **OCR (EasyOCR) + heurística de extracción** y la interfaz
muestra un formulario **autocompletado** con comercio, fecha y valor total para aprobarlo y sumarlo al reporte de gastos.

> Taller 4 · Python + ML + FastAPI · Proyecto 5 · Monorepo `frontend/` (Django → Vercel) + `backend/` (FastAPI → Render)

<table>
<tr>
<td width="62%"><img src="docs/reporte.png" alt="Reporte de gastos"/></td>
<td width="38%" align="center"><img src="docs/movil.png" alt="Versión móvil" width="240"/></td>
</tr>
</table>

---

## 🔗 Enlaces

| Recurso | URL |
|---|---|
| 🖥️ **Frontend** (Django en Vercel) | ⚠️ COMPLETAR → `https://<tu-proyecto>.vercel.app` |
| ⚙️ **Backend** (FastAPI en Render) | ⚠️ COMPLETAR → `https://<tu-servicio>.onrender.com` |
| 📘 **Swagger / OpenAPI** | `<backend>/docs` · esquema en `<backend>/openapi.json` |

> ⏳ El backend gratuito de Render se duerme tras ~15 min sin uso: la primera petición puede tardar hasta 1 minuto.
> La interfaz lo despierta sola al abrir la página (indicador «Servidor listo» arriba a la derecha).

## 👥 Integrantes

| # | Integrante | Rol |
|---|---|---|
| 1 | Jacobo Paniagua | **Arquitecto Backend & FastAPI** (servidor, CORS, esquemas Pydantic, Swagger, Render) |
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
  subgraph REN["⚙️ FastAPI + Uvicorn (Render)"]
    R["routers/receipts<br/>validación Pydantic"]
    X["services/extraction<br/>hilo + lock"]
    P["ai/pipeline<br/>preprocess → EasyOCR → parser"]
    M[("services/store<br/>memoria, thread-safe")]
    R --> X --> P
    R --> M
  end
  NAV -->|HTML / JS / CSS| VER
  NAV -->|"fetch (multipart / JSON) · CORS estricto"| R
  D -->|"requests · summary"| R
```

**💡 Decisiones clave**

- El navegador habla **directo con la API** (`fetch`) para no pasar la imagen por la función serverless de Vercel (límite de tiempo y de tamaño). Django sirve las páginas y arma el reporte consultando la API con `requests` en el servidor; si el backend está dormido, la página se degrada y el navegador reintenta.
- **OCR en CPU**: EasyOCR (`es`+`en`, cuantizado, 1 hilo de torch) con reintento de orientación (90°/270°/180°) si la confianza es baja. Un solo OCR a la vez (lock) para no agotar los 512 MB de Render gratis; el modelo se precarga en segundo plano al arrancar y los pesos se descargan en el *build*.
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
│   ├── tests/                   85 pruebas (pytest)
│   ├── data/samples/            fotos de prueba + ground_truth.json
│   ├── requirements.txt · requirements-dev.txt · render.yaml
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
| ☁️ Despliegue | Render (backend) · Vercel `@vercel/python` (frontend) |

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
| `ALLOWED_ORIGINS` | Backend | `http://localhost:8001,http://127.0.0.1:8001` | Orígenes CORS permitidos (añadir el dominio de Vercel, sin `/` final) |
| `OCR_ENGINE` | Backend | `easyocr` | `easyocr` o `rapidocr` (respaldo liviano) |
| `MAX_IMAGE_SIDE` | Backend | `1280` | Lado máximo (px) al que se reduce la imagen antes del OCR |
| `MAX_UPLOAD_MB` | Backend | `8` | Tamaño máximo de la foto |
| `WARMUP_ON_STARTUP` | Backend | `true` | Precarga el modelo al arrancar |
| `OMP_NUM_THREADS` | Backend | – | `1` en Render gratis |
| `API_BASE_URL` | Frontend | `http://localhost:8000` | URL pública del backend (sin `/` final) |
| `DJANGO_SECRET_KEY` | Frontend | dev | **Obligatoria en Vercel** |
| `DJANGO_DEBUG` | Frontend | `False` | `True` solo en desarrollo |
| `DJANGO_ALLOWED_HOSTS` | Frontend | – | Dominios extra (los `*.vercel.app` ya están permitidos) |

## 🧪 Pruebas

```bash
# Backend (85 pruebas)
cd backend && python -m pytest -v
# Frontend: Django + JavaScript
cd frontend && python manage.py test -v 2 && node --test tests_js/lib.test.js
# App desplegada (end-to-end con una foto real)
python scripts/smoke_prod.py --frontend https://<vercel> --backend https://<render> --image backend/data/samples/Factura1.jpg
```

| Capa | Herramienta | Pruebas |
|---|---|:--:|
| Backend | pytest | **85** |
| Frontend Django | `manage.py test` | **29** |
| Frontend JavaScript | `node --test` | **14** |

Plan completo y lista de verificación manual en [`docs/TESTING.md`](docs/TESTING.md).
Trazabilidad contra el enunciado en [`docs/REQUISITOS.md`](docs/REQUISITOS.md).

## ☁️ Despliegue

Guía paso a paso (Render + Vercel + CORS + verificación) en [`docs/DEPLOY.md`](docs/DEPLOY.md).

| Servicio | Configuración |
|---|---|
| ⚙️ Render | Web Service · Root Directory `backend` · Build `pip install -r requirements.txt && python -m scripts.download_models` · Start `uvicorn app.main:app --host 0.0.0.0 --port $PORT` · Health check `/health` |
| ▲ Vercel | Root Directory `frontend` · Framework *Other* · usa `vercel.json` y `config/wsgi.py` |

## ⚠️ Limitaciones conocidas

- Los recibos guardados no persisten si el backend se reinicia (memoria).
- La precisión del OCR depende de la foto: buena luz, recibo recto y sin arrugas. Con confianza < 60 % la interfaz pide revisar los datos.
- Render gratis: arranque en frío (30–60 s) y 512 MB de RAM; si el OCR excede la memoria, usar `OCR_ENGINE=rapidocr`.

## 📜 Historial de commits (hitos)

1. `feat(setup)`: estructura base de Django y FastAPI con configuración de despliegue.
2. `feat(ai-core)`: modelo preentrenado (EasyOCR) y lógica de procesamiento de imagen.
3. `feat(api)`: endpoints REST y documentación Swagger.
4. `feat(ui-cam)`: interfaz Django con captura de cámara web y consumo de la API.

<div align="center">

Hecho con ☕ para el **Taller 4 · Python + ML + FastAPI**

</div>
