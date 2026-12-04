# Arquitectura

## Vista general

```
Navegador ──(HTML/CSS/JS)──► Django en Vercel (sin BD)
    │
    └──(fetch multipart / JSON, CORS)──► FastAPI + Uvicorn en Render
                                          ├─ routers/receipts.py   (HTTP, validación, códigos de error)
                                          ├─ services/extraction.py (hilo + lock: 1 OCR a la vez)
                                          ├─ ai/  preprocess → EasyOCR → parser
                                          └─ services/store.py    (memoria, thread-safe)
Django ──(requests, server-side)──► GET /api/v1/receipts/summary   (solo para armar /reporte/)
```

## Flujo «Digitalizar recibo»

1. `getUserMedia` abre la cámara (trasera en celulares) → `<video>`.
2. Al pulsar **Digitalizar recibo**, el fotograma se dibuja en un `<canvas>` (máx. 1600 px) y `canvas.toBlob` produce un JPEG.
3. `POST /api/v1/receipts/extract` (multipart) → el backend: valida tipo/tamaño → `preprocess` (EXIF, resize, deskew, CLAHE) → EasyOCR (reintenta 90°/270°/180° si la confianza es baja) → `parser` (regex/heurística) → `{merchant, date, total_amount, raw_text_lines, confidence}`.
4. El formulario se **autocompleta**; el usuario corrige y pulsa **Aprobar** → validación en el navegador (`lib.js`) y `POST /api/v1/receipts` (validación Pydantic en el servidor).
5. `GET /api/v1/receipts/summary` alimenta el panel «Gastos acumulados» y `/reporte/` (con descarga CSV).

## Decisiones de diseño

| Decisión | Motivo |
|---|---|
| El navegador llama **directo** al backend | La imagen no pasa por la función serverless de Vercel (límite ~4.5 MB de cuerpo y ~10 s). |
| Django sin BD, sin sesiones, sin CSRF | No escribe nada; solo sirve páginas y arma el reporte. `DATABASES = {}`. |
| `/reporte/` se renderiza en servidor y se degrada | Si Render está dormido, la página carga igual y el navegador reintenta (`waitForApi`). |
| CORS estricto (`ALLOWED_ORIGINS`) | Solo el dominio de Vercel puede llamar a la API desde un navegador. |
| CSP `script-src 'self'` + `Permissions-Policy: camera=(self)` | Sin scripts en línea; la cámara solo para el propio sitio. `connect-src` limita las llamadas a la API configurada. |
| Texto del OCR siempre con `textContent` / autoescape | Evita XSS por contenido de un recibo malicioso. |
| 1 OCR a la vez (lock) + precarga en segundo plano | Render gratis tiene 512 MB y 0.1 CPU; evita agotar memoria y el timeout de arranque. |
| Pesos de EasyOCR en el *build* (`scripts.download_models`) | Cumple el requisito de no descargar en caliente. |
| Almacén en memoria | Permitido por el enunciado; se pierde al reiniciar (limitación documentada). |

## Módulos del frontend

| Archivo | Responsabilidad |
|---|---|
| `config/settings.py` | Variables de entorno, seguridad, WhiteNoise. Falla si falta `DJANGO_SECRET_KEY` en Vercel. |
| `scanner/views.py` | `index`, `report`, `health`. |
| `scanner/api_client.py` | Cliente `requests` con errores amigables (`ApiError`). |
| `scanner/formatting.py` | Pesos colombianos y fechas. |
| `scanner/middleware.py` | CSP y Permissions-Policy. |
| `static/scanner/js/lib.js` | Lógica pura y cliente API (probada con Node). |
| `static/scanner/js/scan.js` | Cámara, captura, formulario, panel. |
| `static/scanner/js/report.js` | Tabla, refresco, CSV. |
