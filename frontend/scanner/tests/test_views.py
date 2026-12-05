import json
import re
from unittest import mock

from django.test import SimpleTestCase, override_settings

from scanner import api_client

SUMMARY = {
    "count": 2,
    "total_amount": 109300.0,
    "receipts": [
        {"id": 2, "merchant": "DROGUERIA LA ECONOMIA", "date": "2026-11-28", "total_amount": 23900.0, "created_at": "2026-12-03T15:25:10Z"},
        {"id": 1, "merchant": "FERRETERIA CENTRAL", "date": "2026-11-30", "total_amount": 85400.0, "created_at": "2026-12-03T15:20:41Z"},
    ],
}


def app_config(html: str) -> dict:
    match = re.search(r'<script id="app-config" type="application/json">(.*?)</script>', html, re.S)
    assert match, "no se encontró el bloque app-config"
    return json.loads(match.group(1))


@override_settings(API_BASE_URL="https://api.example.com")
class IndexViewTests(SimpleTestCase):
    def test_index_renders_scanner_ui(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        for element in (
            'id="video"', 'id="canvas"', 'id="btn-start"', "Digitalizar recibo",
            'id="f-merchant"', 'id="f-date"', 'id="f-total"', "Aprobar y sumar al reporte",
        ):
            self.assertIn(element, html)

    def test_index_injects_api_url_for_javascript(self):
        html = self.client.get("/").content.decode()
        self.assertEqual(app_config(html), {"apiUrl": "https://api.example.com"})

    def test_index_loads_static_scripts(self):
        html = self.client.get("/").content.decode()
        for path in ("/static/scanner/js/lib.js", "/static/scanner/js/scan.js", "/static/scanner/css/app.css"):
            self.assertIn(path, html)

    def test_only_get_is_allowed(self):
        self.assertEqual(self.client.post("/").status_code, 405)


@override_settings(API_BASE_URL="https://api.example.com")
class ReportViewTests(SimpleTestCase):
    @mock.patch("scanner.views.api_client.get_summary", return_value=SUMMARY)
    def test_report_shows_rows_and_total(self, _summary):
        response = self.client.get("/reporte/")
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn("FERRETERIA CENTRAL", html)
        self.assertIn("DROGUERIA LA ECONOMIA", html)
        self.assertIn("$ 109.300", html)      # total acumulado
        self.assertIn("$ 85.400", html)
        self.assertIn("30/11/2026", html)
        self.assertIn('data-needs-client="0"', html)

    @mock.patch("scanner.views.api_client.get_summary", side_effect=api_client.ApiError("Backend dormido"))
    def test_report_degrades_when_api_fails(self, _summary):
        response = self.client.get("/reporte/")
        self.assertEqual(response.status_code, 200)          # nunca un 500
        html = response.content.decode()
        self.assertIn("Backend dormido", html)
        self.assertIn('data-needs-client="1"', html)          # el navegador reintentará
        self.assertIn("$ 0", html)

    @mock.patch("scanner.views.api_client.get_summary", return_value={"count": 0, "total_amount": 0.0, "receipts": []})
    def test_report_empty_state(self, _summary):
        html = self.client.get("/reporte/").content.decode()
        self.assertIn("Todavía no hay recibos aprobados", html)

    @mock.patch(
        "scanner.views.api_client.get_summary",
        return_value={"count": 1, "total_amount": 1.0, "receipts": [{"id": 1, "merchant": "<script>alert(1)</script>", "date": "2026-11-30", "total_amount": 1.0}]},
    )
    def test_report_escapes_html_from_ocr(self, _summary):
        html = self.client.get("/reporte/").content.decode()
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertIn("&lt;script&gt;", html)


@override_settings(API_BASE_URL="https://api.example.com")
class HealthViewTests(SimpleTestCase):
    def test_health_ok(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "ok")
        self.assertEqual(body["api_base_url"], "https://api.example.com")

    def test_unknown_route_is_404(self):
        self.assertEqual(self.client.get("/no-existe/").status_code, 404)


class SecurityHeadersTests(SimpleTestCase):
    @override_settings(API_BASE_URL="https://api.example.com")
    def test_headers_allow_camera_and_the_api_only(self):
        response = self.client.get("/")
        self.assertIn("camera=(self)", response["Permissions-Policy"])
        csp = response["Content-Security-Policy"]
        self.assertIn("connect-src 'self' https://api.example.com", csp)
        self.assertIn("script-src 'self'", csp)
        self.assertNotIn("unsafe-inline", csp)
        self.assertEqual(response["X-Frame-Options"], "DENY")
    