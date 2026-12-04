import argparse
import json
import mimetypes
import re
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

RESULTS: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    RESULTS.append((name, ok, detail))
    print(f"{'OK  ' if ok else 'FAIL'} {name}" + (f"  -> {detail}" if detail and not ok else ""))
    return ok


def http(method, url, data=None, headers=None, timeout=180):
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return res.status, dict(res.headers), res.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()
    except Exception as e:  # DNS, timeout, SSL...
        return 0, {}, str(e).encode()


def multipart(path: Path):
    boundary = uuid.uuid4().hex
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    head = f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{path.name}"\r\nContent-Type: {mime}\r\n\r\n'
    body = head.encode() + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    return body, {"Content-Type": f"multipart/form-data; boundary={boundary}"}


def check_readme(readme: Path) -> None:
    text = readme.read_text(encoding="utf-8") if readme.exists() else ""
    check("README.md existe", bool(text), str(readme))
    pend = re.findall(r"(COMPLETAR[^\n|]*|_pendiente_|\(nombre \d\)|<TU[^>\n]*>|tu-app\.vercel|tu-api\.onrender)", text, re.I)
    check("README sin pendientes por completar", not pend, f"quedan: {sorted(set(pend))[:6]}")
    check("README con enlaces https desplegados", len(re.findall(r"https://[\w.-]+\.(?:vercel\.app|onrender\.com)", text)) >= 2)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--frontend")
    ap.add_argument("--backend")
    ap.add_argument("--image")
    ap.add_argument("--readme", default="README.md")
    ap.add_argument("--readme-only", action="store_true")
    a = ap.parse_args()

    check_readme(Path(a.readme))
    if not a.readme_only:
        if not (a.frontend and a.backend):
            ap.error("indica --frontend y --backend (o usa --readme-only)")
        fe, be = a.frontend.rstrip("/"), a.backend.rstrip("/")

        print("\n-- Backend (si Render estaba dormido, la primera llamada tarda ~1 min)")
        s, _, b = http("GET", f"{be}/health")
        check("backend /health = 200 y status ok", s == 200 and b'"ok"' in b, f"{s} {b[:80]!r}")
        s, _, b = http("GET", f"{be}/openapi.json")
        paths = json.loads(b).get("paths", {}) if s == 200 else {}
        check("Swagger: POST /api/v1/receipts/extract documentado", "post" in paths.get("/api/v1/receipts/extract", {}))
        check("Swagger: GET /api/v1/receipts/summary documentado", "get" in paths.get("/api/v1/receipts/summary", {}))
        s, _, _ = http("GET", f"{be}/docs")
        check("Swagger UI /docs responde 200", s == 200, str(s))
        s, h, _ = http("OPTIONS", f"{be}/api/v1/receipts/extract", headers={"Origin": fe, "Access-Control-Request-Method": "POST"})
        h = {k.lower(): v for k, v in h.items()}
        check("CORS permite el dominio del frontend", h.get("access-control-allow-origin") == fe, f"{s} {h.get('access-control-allow-origin')}")
        s, h, _ = http("OPTIONS", f"{be}/api/v1/receipts/extract", headers={"Origin": "https://sitio-malicioso.example", "Access-Control-Request-Method": "POST"})
        check("CORS bloquea otros dominios", "access-control-allow-origin" not in {k.lower() for k in h})

        print("\n-- Frontend")
        s, home_h, b = http("GET", f"{fe}/")
        html = b.decode("utf-8", "replace")
        check("frontend / = 200", s == 200, str(s))
        check("página con botón 'Digitalizar recibo'", "Digitalizar recibo" in html)
        check("la página apunta al backend correcto", be in html, "revisa API_BASE_URL en Vercel")
        for js in re.findall(r'/static/[\w/.-]+\.(?:js|css)', html):
            s, _, _ = http("GET", fe + js.split("?")[0])
            check(f"estático {js} = 200", s == 200, str(s))
        s, _, _ = http("GET", f"{fe}/reporte/")
        check("frontend /reporte/ = 200", s == 200, str(s))
        s, _, _ = http("GET", f"{fe}/health")
        check("frontend /health = 200", s == 200, str(s))
        h = {k.lower(): v for k, v in home_h.items()}
        check("frontend permite la cámara (Permissions-Policy)", "camera=(self)" in h.get("permissions-policy", ""))
        check("frontend servido por HTTPS (requisito de getUserMedia)", fe.startswith("https://") or "localhost" in fe or "127.0.0.1" in fe)

        if a.image:
            print("\n-- Flujo completo con una foto real")
            body, hdr = multipart(Path(a.image))
            s, _, b = http("POST", f"{be}/api/v1/receipts/extract", data=body, headers=hdr)
            ok = s == 200
            data = json.loads(b) if ok else {}
            check("POST /extract = 200", ok, f"{s} {b[:120]!r}")
            check("respuesta con las 5 claves del enunciado", {"merchant", "date", "total_amount", "raw_text_lines", "confidence"} <= data.keys())
            print("     ->", json.dumps(data, ensure_ascii=False))
            if ok and data.get("merchant") and data.get("date") and data.get("total_amount"):
                payload = json.dumps({k: data[k] for k in ("merchant", "date", "total_amount")}).encode()
                s, _, b = http("POST", f"{be}/api/v1/receipts", data=payload, headers={"Content-Type": "application/json"})
                check("POST /receipts = 201", s == 201, f"{s} {b[:120]!r}")
                s, _, b = http("GET", f"{be}/api/v1/receipts/summary")
                sm = json.loads(b) if s == 200 else {}
                check("GET /summary refleja el recibo guardado", sm.get("count", 0) >= 1 and sm.get("total_amount", 0) >= data["total_amount"], str(sm)[:120])
            else:
                print("     (el OCR no leyó los 3 campos: se omite guardar)")

    bad = [n for n, ok, _ in RESULTS if not ok]
    print(f"\n{len(RESULTS) - len(bad)}/{len(RESULTS)} comprobaciones OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())