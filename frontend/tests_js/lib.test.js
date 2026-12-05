// Pruebas de las utilidades de lib.js. Ejecutar (Node 18+):  node --test tests_js/lib.test.js
const test = require("node:test");
const assert = require("node:assert/strict");
const L = require("../scanner/static/scanner/js/lib.js");

test("formatCOP", () => {
  assert.equal(L.formatCOP(85400), "$ 85.400");
  assert.equal(L.formatCOP(1234567), "$ 1.234.567");
  assert.equal(L.formatCOP(85400.5), "$ 85.400,50");
  assert.equal(L.formatCOP(0), "$ 0");
  assert.equal(L.formatCOP(null), "—");
});

test("parseAmount acepta la convención colombiana", () => {
  const cases = [
    ["85.400", 85400], ["85400", 85400], ["85.400,50", 85400.5], ["85,5", 85.5], ["85400.5", 85400.5],
    ["$ 1.234.567", 1234567], ["1.234.567,89", 1234567.89], ["  23.900 ", 23900], ["0", 0],
  ];
  for (const [text, expected] of cases) assert.equal(L.parseAmount(text), expected, text);
  for (const bad of ["", "abc", "12a", "1,2,3x", null, undefined, "8.5.4,2,1"]) assert.equal(L.parseAmount(bad), null, String(bad));
});

test("formatAmountField y parseAmount son inversos", () => {
  for (const v of [85400, 23900, 1234567, 85400.5, 0.5, 100]) {
    assert.equal(L.parseAmount(L.formatAmountField(v)), v, String(v));
  }
});

test("scaleToFit conserva la proporción y no agranda", () => {
  assert.deepEqual(L.scaleToFit(800, 600, 1600), { width: 800, height: 600 });
  assert.deepEqual(L.scaleToFit(3200, 1600, 1600), { width: 1600, height: 800 });
  assert.deepEqual(L.scaleToFit(1000, 4000, 1600), { width: 400, height: 1600 });
});

test("todayISO / addDaysISO", () => {
  assert.equal(L.todayISO(new Date(2026, 11, 4, 23, 59)), "2026-12-04");
  assert.equal(L.addDaysISO("2026-12-31", 1), "2027-01-01");
  assert.equal(L.addDaysISO("2026-03-01", -1), "2026-02-28");
});

test("validateReceipt", () => {
  const ok = L.validateReceipt({ merchant: " Ferretería ", date: "2026-11-30", total: "85.400" }, "2026-12-04");
  assert.equal(ok.ok, true);
  assert.deepEqual(ok.values, { merchant: "Ferretería", date: "2026-11-30", total_amount: 85400 });

  const empty = L.validateReceipt({ merchant: "", date: "", total: "" }, "2026-12-04");
  assert.deepEqual(Object.keys(empty.errors).sort(), ["date", "merchant", "total"]);

  assert.ok(L.validateReceipt({ merchant: "X", date: "2026-12-20", total: "5" }, "2026-12-04").errors.date);   // futura
  assert.equal(L.validateReceipt({ merchant: "X", date: "2026-12-05", total: "5" }, "2026-12-04").ok, true);   // mañana se tolera
  assert.ok(L.validateReceipt({ merchant: "X", date: "2026-11-30", total: "0" }, "2026-12-04").errors.total);
  assert.ok(L.validateReceipt({ merchant: "X", date: "2026-11-30", total: "-5" }, "2026-12-04").errors.total);
  assert.ok(L.validateReceipt({ merchant: "X".repeat(121), date: "2026-11-30", total: "5" }, "2026-12-04").errors.merchant);
});

test("confidenceLevel", () => {
  assert.equal(L.confidenceLevel(0.87).level, "high");
  assert.equal(L.confidenceLevel(0.87).pct, 87);
  assert.equal(L.confidenceLevel(0.65).level, "medium");
  assert.equal(L.confidenceLevel(0.3).level, "low");
  assert.equal(L.confidenceLevel(undefined).pct, 0);
});

test("mensajes de error de cámara y de API", () => {
  assert.match(L.cameraErrorMessage({ name: "NotAllowedError" }), /denegado/);
  assert.match(L.cameraErrorMessage({ name: "NotFoundError" }), /ninguna cámara/);
  assert.match(L.cameraErrorMessage({ name: "NotReadableError" }), /otra aplicación/);
  assert.match(L.cameraErrorMessage(null, false), /seguras/);
  assert.match(L.apiErrorMessage(415, {}), /JPG, PNG o WebP/);
  assert.equal(L.apiErrorMessage(400, { detail: "El archivo no es una imagen válida" }), "El archivo no es una imagen válida");
  assert.equal(L.apiErrorMessage(422, { detail: [{ msg: "La fecha no puede ser futura" }] }), "La fecha no puede ser futura");
  assert.match(L.apiErrorMessage(503, null), /arrancando/);
});

test("buildCsv: BOM, separador ; y escape de comillas", () => {
  const csv = L.buildCsv([{ id: 1, merchant: 'Tienda "El Sol"; Centro', date: "2026-11-30", total_amount: 85400 }]);
  assert.ok(csv.startsWith("﻿id;comercio;fecha;valor_total_cop\r\n"));
  assert.ok(csv.includes('1;"Tienda ""El Sol""; Centro";2026-11-30;85400'));
});

// ---- cliente de la API con fetch simulado
function fakeFetch(handler) {
  const calls = [];
  const fn = async (url, opts) => {
    calls.push({ url, opts });
    const { status = 200, body = {} } = await handler(url, opts);
    return { ok: status >= 200 && status < 300, status, text: async () => JSON.stringify(body) };
  };
  fn.calls = calls;
  return fn;
}

test("api.extract envía multipart sin Content-Type manual", async () => {
  const f = fakeFetch(() => ({ body: { merchant: "X", date: "2026-11-30", total_amount: 1, raw_text_lines: 3, confidence: 0.9 } }));
  const api = L.createApi("https://api.test/", f);
  const data = await api.extract(new Blob(["x"], { type: "image/jpeg" }), "r.jpg");
  assert.equal(data.merchant, "X");
  assert.equal(f.calls[0].url, "https://api.test/api/v1/receipts/extract");
  assert.equal(f.calls[0].opts.method, "POST");
  assert.ok(f.calls[0].opts.body instanceof FormData);
  assert.equal(f.calls[0].opts.body.get("file").name, "r.jpg");
  assert.equal(f.calls[0].opts.headers, undefined);
});

test("api.save envía JSON", async () => {
  const f = fakeFetch(() => ({ status: 201, body: { id: 1 } }));
  const api = L.createApi("https://api.test", f);
  await api.save({ merchant: "X", date: "2026-11-30", total_amount: 5 });
  assert.equal(f.calls[0].opts.headers["Content-Type"], "application/json");
  assert.deepEqual(JSON.parse(f.calls[0].opts.body), { merchant: "X", date: "2026-11-30", total_amount: 5 });
});

test("errores HTTP, de red y de timeout se traducen", async () => {
  const api415 = L.createApi("http://a", fakeFetch(() => ({ status: 415, body: { detail: "x" } })));
  await assert.rejects(api415.summary(), (e) => e.kind === "http" && e.status === 415 && /JPG/.test(e.message));

  const apiNet = L.createApi("http://a", async () => { throw new TypeError("Failed to fetch"); });
  await assert.rejects(apiNet.summary(), (e) => e.kind === "network");

  const apiAbort = L.createApi("http://a", async () => { const e = new Error("x"); e.name = "AbortError"; throw e; });
  await assert.rejects(apiAbort.summary(), (e) => e.kind === "timeout");
});

test("waitForApi reintenta hasta que el backend despierta", async () => {
  let n = 0;
  const api = { health: async () => { if (++n < 3) throw new Error("dormido"); return {}; } };
  const states = [];
  const ok = await L.waitForApi(api, (s) => states.push(s), { intervalMs: 5, maxMs: 5000 });
  assert.equal(ok, true);
  assert.equal(n, 3);
  assert.equal(states.at(-1), "ok");
  assert.ok(states.includes("wait"));
});

test("waitForApi se rinde al superar maxMs", async () => {
  const api = { health: async () => { throw new Error("caído"); } };
  const states = [];
  const ok = await L.waitForApi(api, (s) => states.push(s), { intervalMs: 5, maxMs: 30 });
  assert.equal(ok, false);
  assert.equal(states.at(-1), "down");
});