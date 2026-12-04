# Trazabilidad contra el enunciado (Proyecto 5)

Estado: ✅ cumplido y probado · 🟡 requiere acción del equipo al desplegar.

## Requisitos transversales

| Requisito | Estado | Evidencia |
|---|---|---|
| Monorepo `/frontend` y `/backend` | ✅ | estructura del repo |
| Django en Vercel con `vercel.json` y `wsgi.py`, sin BD pesada | ✅ | `frontend/vercel.json`, `config/wsgi.py` (expone `app`), `DATABASES = {}` |
| Interfaz responsiva: video en vivo, controles de captura, panel de resultados | ✅ | `templates/scanner/index.html`; e2e en 1280 px y 390 px |
| FastAPI + Uvicorn en Render | ✅ | `backend/render.yaml`, `docs/DEPLOY.md` |
| `CORSMiddleware` estricto con el dominio de Vercel | ✅🟡 | `ALLOWED_ORIGINS`; smoke_prod comprueba que bloquea otros dominios. Falta poner el dominio real en Render |
| Pesos descargados en *build* | ✅ | `python -m scripts.download_models` en el Build Command |
| Swagger: `summary`, `description`, modelos Pydantic y ejemplos | ✅ | `/docs`; `tests/test_api.py` |
| 4 commits hito con los mensajes exactos | 🟡 | `git log --oneline` en `main` (ver guía) |
| README técnico con integrantes y enlaces desplegados | 🟡 | `README.md`: completar nombres y URLs |
| Exposición 7 de diciembre | 🟡 | guion sugerido abajo |

## Proyecto 5

| Requisito | Estado | Evidencia |
|---|---|---|
| Modelo preentrenado EasyOCR + regex/heurística | ✅ | `backend/app/ai/` |
| Detección de orientación | ✅ | reintento 90°/270°/180° + deskew (`pipeline.py`, `preprocess.py`) |
| Flujo de cámara: encuadrar y pulsar «Digitalizar recibo» | ✅ | `scan.js`; e2e con cámara simulada |
| Formulario autocompletado con comercio, fecha y total, para aprobar y sumar al reporte | ✅ | `#receipt-form` + `POST /api/v1/receipts` |
| `POST /api/v1/receipts/extract` → `{merchant, date, total_amount, raw_text_lines, confidence}` | ✅ | `tests/test_api.py` |
| `GET /api/v1/receipts/summary` → lista validada y total acumulado | ✅ | `tests/test_api.py`; `/reporte/` |
| Manejo de errores HTTP | ✅ | 400/413/415/422/500 documentados en `docs/API.md` |

## Guion de la exposición (≤ 20 min)

1. Problema y solución (2 min). 2. Arquitectura y por qué la imagen va directo al backend (3). 3. Demo en vivo con una factura real: cámara → formulario → aprobar → reporte → CSV (5). 4. IA: EasyOCR, preprocesamiento, parser, métricas con `evaluate.py` (4). 5. Swagger y pruebas: 85 + 29 + 14 + e2e (3). 6. Flujo de Git: ramas personales, PR y *squash* a 4 commits (2). 7. Limitaciones y mejoras (1).
