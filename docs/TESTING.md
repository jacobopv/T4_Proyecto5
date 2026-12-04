# Plan de pruebas

| Capa | Comando (desde la carpeta) | Qué cubre | Cantidad |
|---|---|---|---|
| Backend | `cd backend && python -m pytest -v` | parser, preprocesamiento, motor OCR, pipeline, esquemas, store, extracción, API completa | 85 |
| Frontend Django | `cd frontend && python manage.py test -v 2` | vistas, cliente de la API, formato COP/fecha, settings/Vercel, cabeceras de seguridad | 29 |
| Frontend JS | `cd frontend && node --test tests_js/lib.test.js` | parseo de montos, validación, CSV, cliente API, reintentos | 14 |
| Navegador real | `python scripts/e2e_browser.py ...` (opcional, requiere Playwright) | cámara → captura → autocompletado → aprobar → reporte → CSV, errores, móvil | 45 |
| Producción | `python scripts/smoke_prod.py ...` | backend, Swagger, CORS, frontend, estáticos y flujo con una foto real | ~25 |

## Pruebas con el backend simulado (sin EasyOCR)
```bash
python scripts/mock_api.py --port 8000 &
cd frontend && python manage.py runserver 8001 &
python scripts/e2e_browser.py --frontend http://localhost:8001 --backend http://localhost:8000 --mock
```

## Lista manual (antes de entregar)
- [ ] `https://<render>/docs` muestra los 4 endpoints con ejemplos.
- [ ] Frontend: indicador verde «Servidor listo».
- [ ] Activar cámara → ver video → **Digitalizar recibo** → el formulario se autocompleta.
- [ ] Corregir un dato a mano → **Aprobar** → aparece en «Gastos acumulados».
- [ ] `/reporte/` coincide con el panel y **Descargar CSV** abre bien en Excel.
- [ ] Cámara denegada → mensaje claro y opción de subir foto.
- [ ] En el celular (HTTPS) se usa la cámara trasera.
- [ ] README sin «COMPLETAR» (`python scripts/smoke_prod.py --readme-only`).
- [ ] `git log --oneline` en `main` muestra exactamente 4 commits.
