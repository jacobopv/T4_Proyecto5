# Documentación de la API – Escáner de Facturas y Recibos

Base URL local: `http://localhost:8000` · Swagger interactivo: `/docs` · Esquema OpenAPI: `/openapi.json`

## Flujo de uso

```
Foto del recibo ──► POST /api/v1/receipts/extract ──► el usuario revisa/corrige los campos
                                                              │
        GET /api/v1/receipts/summary ◄── POST /api/v1/receipts (guardar recibo aprobado)
```

## Endpoints

| Método | Ruta | Qué hace | Éxito |
|---|---|---|---|
| GET | `/health` | Estado del servicio (healthcheck de Render) | 200 |
| POST | `/api/v1/receipts/extract` | Recibe la imagen y devuelve comercio, fecha y total (no guarda nada) | 200 |
| POST | `/api/v1/receipts` | Guarda un recibo validado por el usuario | 201 |
| GET | `/api/v1/receipts/summary` | Lista de recibos validados y monto total acumulado | 200 |

### POST `/api/v1/receipts/extract`
Petición `multipart/form-data` con el campo **`file`** (JPG, PNG o WebP, máximo 8 MB).

Respuesta 200:
```json
{
  "merchant": "FERRETERIA CENTRAL",
  "date": "2026-11-30",
  "total_amount": 85400.0,
  "raw_text_lines": 14,
  "confidence": 0.87
}
```
`merchant`, `date` y `total_amount` pueden venir en `null` si el OCR no los encontró. `confidence` (0 a 1) menor de 0.6 indica que conviene revisar los datos.

### POST `/api/v1/receipts`
Petición JSON:
```json
{"merchant": "FERRETERIA CENTRAL", "date": "2026-11-30", "total_amount": 85400.0}
```
Reglas: `merchant` no vacío (máx. 120), `date` AAAA-MM-DD y no futura, `total_amount` mayor que 0.

Respuesta 201:
```json
{"merchant": "FERRETERIA CENTRAL", "date": "2026-11-30", "total_amount": 85400.0, "id": 1, "created_at": "2026-12-03T15:20:41Z"}
```

### GET `/api/v1/receipts/summary`
Respuesta 200 (el más reciente primero):
```json
{
  "count": 2,
  "total_amount": 109300.0,
  "receipts": [
    {"id": 2, "merchant": "DROGUERIA LA ECONOMIA", "date": "2026-11-28", "total_amount": 23900.0, "created_at": "2026-12-03T15:25:10Z"},
    {"id": 1, "merchant": "FERRETERIA CENTRAL", "date": "2026-11-30", "total_amount": 85400.0, "created_at": "2026-12-03T15:20:41Z"}
  ]
}
```

## Errores

| Código | Cuándo | Cuerpo |
|---|---|---|
| 400 | Archivo vacío o que no es una imagen válida | `{"detail": "El archivo no es una imagen válida"}` |
| 413 | La imagen pesa más de 8 MB | `{"detail": "La imagen supera el tamaño máximo de 8 MB."}` |
| 415 | El archivo no es JPG, PNG ni WebP | `{"detail": "Formato no soportado. Use una imagen JPG, PNG o WebP."}` |
| 422 | Falta un campo o un valor no cumple las reglas (lo genera FastAPI) | `{"detail": [{"loc": [...], "msg": "...", "type": "..."}]}` |
| 500 | Falla interna del OCR | `{"detail": "No se pudo procesar la imagen"}` |

## Ejemplos

**curl**
```bash
curl -F "file=@data/samples/Factura1.jpg" http://localhost:8000/api/v1/receipts/extract

curl -X POST http://localhost:8000/api/v1/receipts \
  -H "Content-Type: application/json" \
  -d '{"merchant":"FERRETERIA CENTRAL","date":"2026-11-30","total_amount":85400}'

curl http://localhost:8000/api/v1/receipts/summary
```

**JavaScript (para la cámara del commit 4)**: el frame del `<canvas>` se envía como archivo.
```javascript
const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.9));
const form = new FormData();
form.append("file", blob, "recibo.jpg");
const res = await fetch(`${API_URL}/api/v1/receipts/extract`, { method: "POST", body: form });
if (!res.ok) throw new Error((await res.json()).detail);
const data = await res.json(); // { merchant, date, total_amount, raw_text_lines, confidence }
```
No se debe poner el header `Content-Type` a mano con `FormData`: el navegador agrega el `boundary` solo.

## Notas
- Los recibos guardados viven **en memoria**: se pierden si el servidor se reinicia (en Render gratis ocurre tras ~15 min sin uso).
- La primera petición después de un reposo puede tardar 30 a 60 s (arranque del servidor y carga del modelo).
- El OCR procesa una imagen a la vez; si llegan varias simultáneas, esperan en cola.
- CORS: solo se aceptan los orígenes de la variable `ALLOWED_ORIGINS` (el dominio de Vercel y `localhost`).
