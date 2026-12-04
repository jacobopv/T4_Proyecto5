/**
 * lib.js — utilidades puras y cliente de la API (sin dependencias).
 * Funciona en el navegador (window.ScannerLib) y en Node (module.exports) para poder probarlo.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.ScannerLib = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  // ------------------------------------------------------------------ formato de valores
  /** 85400 -> "$ 85.400" */
  function formatCOP(value) {
    if (
      value === null ||
      value === undefined ||
      value === "" ||
      isNaN(Number(value))
    )
      return "—";
    var n = Number(value);
    var whole = Math.abs(n - Math.round(n)) < 0.005;
    var text = whole
      ? String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ".")
      : n
          .toFixed(2)
          .replace(".", ",")
          .replace(/\B(?=(\d{3})+(?!\d))/g, ".");
    return "$ " + text;
  }

  /** Valor para el campo de texto del formulario: 85400 -> "85.400"; 85400.5 -> "85.400,50". */
  function formatAmountField(value) {
    if (value === null || value === undefined || isNaN(Number(value)))
      return "";
    return formatCOP(value).replace("$ ", "");
  }

  /**
   * Convierte lo que escribe el usuario en número, con la convención colombiana:
   *  "85.400" -> 85400 · "85400" -> 85400 · "85.400,50" -> 85400.5 · "85,5" -> 85.5 · "$ 1.234.567" -> 1234567
   * Devuelve null si no es un número válido.
   */
  function parseAmount(text) {
    if (text === null || text === undefined) return null;
    var s = String(text).replace(/[\s$]/g, "");
    if (!s || !/^[0-9.,]+$/.test(s)) return null;
    var lastDot = s.lastIndexOf("."),
      lastComma = s.lastIndexOf(",");
    var decimalSep = null;
    if (lastDot !== -1 && lastComma !== -1) {
      decimalSep = lastDot > lastComma ? "." : ",";
    } else if (lastDot !== -1 || lastComma !== -1) {
      var sep = lastDot !== -1 ? "." : ",";
      var parts = s.split(sep);
      var repeated = parts.length > 2;
      var thousands = parts[parts.length - 1].length === 3; // "85.400" => miles
      decimalSep = repeated || thousands ? null : sep;
    }
    var intPart = s,
      decPart = "";
    if (decimalSep) {
      var i = s.lastIndexOf(decimalSep);
      intPart = s.slice(0, i);
      decPart = s.slice(i + 1);
      if (/[.,]/.test(decPart)) return null;
    }
    // la parte entera es "85400" o con miles bien formados ("1.234.567", un solo tipo de separador)
    if (
      !/^\d+$/.test(intPart) &&
      !/^\d{1,3}([.]\d{3})+$|^\d{1,3}([,]\d{3})+$/.test(intPart)
    )
      return null;
    intPart = intPart.replace(/[.,]/g, "");
    if (!intPart && !decPart) return null;
    var n = Number((intPart || "0") + (decPart ? "." + decPart : ""));
    return isFinite(n) ? n : null;
  }

  /** Fecha local de hoy en formato AAAA-MM-DD (no UTC, para no adelantar el día de noche). */
  function todayISO(now) {
    var d = now || new Date();
    var p = function (x) {
      return String(x).padStart(2, "0");
    };
    return d.getFullYear() + "-" + p(d.getMonth() + 1) + "-" + p(d.getDate());
  }

  function addDaysISO(iso, days) {
    var parts = iso.split("-").map(Number);
    return todayISO(new Date(parts[0], parts[1] - 1, parts[2] + days));
  }

  // ------------------------------------------------------------------ imagen
  /** Reduce (w,h) para que el lado mayor no pase de max, conservando la proporción. */
  function scaleToFit(w, h, max) {
    var longest = Math.max(w, h);
    if (longest <= max) return { width: w, height: h };
    var k = max / longest;
    return { width: Math.round(w * k), height: Math.round(h * k) };
  }

  // ------------------------------------------------------------------ validación y mensajes
  function confidenceLevel(c) {
    var pct = Math.round(Math.max(0, Math.min(1, Number(c) || 0)) * 100);
    if (c >= 0.75)
      return {
        level: "high",
        pct: pct,
        hint: "Lectura clara. Aun así, confirma los datos.",
      };
    if (c >= 0.6)
      return {
        level: "medium",
        pct: pct,
        hint: "Lectura aceptable. Revisa los datos antes de aprobar.",
      };
    return {
      level: "low",
      pct: pct,
      hint: "Lectura dudosa: corrige los campos a mano o toma otra foto con mejor luz.",
    };
  }

  /** Valida el formulario. `today` (AAAA-MM-DD) se inyecta para poder probarlo. */
  function validateReceipt(input, today) {
    var errors = {};
    var merchant = String(input.merchant || "").trim();
    var date = String(input.date || "").trim();
    var total = parseAmount(input.total);

    if (!merchant) errors.merchant = "Escribe el nombre del comercio.";
    else if (merchant.length > 120) errors.merchant = "Máximo 120 caracteres.";

    if (!/^\d{4}-\d{2}-\d{2}$/.test(date))
      errors.date = "Elige la fecha de la compra.";
    else if (date > addDaysISO(today || todayISO(), 1))
      errors.date = "La fecha no puede ser futura.";

    if (total === null) errors.total = "Escribe un valor numérico. Ej: 85.400";
    else if (total <= 0) errors.total = "El valor debe ser mayor que 0.";
    else if (total > 1000000000) errors.total = "El valor es demasiado grande.";

    return {
      ok: Object.keys(errors).length === 0,
      errors: errors,
      values: { merchant: merchant, date: date, total_amount: total },
    };
  }

  function cameraErrorMessage(err, secure) {
    if (secure === false)
      return "El navegador solo permite la cámara en páginas seguras (https o localhost).";
    var name = err && err.name;
    if (name === "NotAllowedError" || name === "SecurityError")
      return "Permiso de cámara denegado. Habilítalo en el candado de la barra de direcciones y vuelve a intentar.";
    if (name === "NotFoundError" || name === "DevicesNotFoundError")
      return "No se encontró ninguna cámara en este dispositivo.";
    if (name === "NotReadableError" || name === "TrackStartError")
      return "La cámara está siendo usada por otra aplicación. Ciérrala e intenta de nuevo.";
    if (name === "OverconstrainedError")
      return "La cámara elegida no soporta la configuración pedida.";
    return "No se pudo abrir la cámara. Puedes subir una foto del recibo.";
  }

  /** Mensaje legible a partir del código HTTP y el cuerpo JSON de la API. */
  function apiErrorMessage(status, body) {
    var detail = body && body.detail;
    if (Array.isArray(detail) && detail.length) detail = detail[0].msg || "";
    if (typeof detail !== "string") detail = "";
    if (status === 415)
      return "Formato no soportado. Usa una imagen JPG, PNG o WebP.";
    if (status === 413)
      return detail || "La imagen es demasiado pesada (máximo 8 MB).";
    if (status === 400) return detail || "El archivo no es una imagen válida.";
    if (status === 422)
      return detail || "Hay datos que no cumplen las reglas del servidor.";
    if (status >= 502 && status <= 504)
      return "El servidor está arrancando o saturado. Espera unos segundos y reintenta.";
    if (status >= 500)
      return (
        detail ||
        "El servidor no pudo procesar la imagen. Intenta con otra foto."
      );
    return detail || "Error inesperado (" + status + ").";
  }

  // ------------------------------------------------------------------ CSV
  function csvCell(value) {
    var s = String(value === null || value === undefined ? "" : value);
    return /[",;\n\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  }

  /** CSV con separador ";" y BOM, para que Excel en español lo abra con tildes y columnas bien. */
  function buildCsv(receipts) {
    var rows = [["id", "comercio", "fecha", "valor_total_cop"]];
    (receipts || []).forEach(function (r) {
      rows.push([r.id, r.merchant, r.date, r.total_amount]);
    });
    return (
      "﻿" +
      rows
        .map(function (row) {
          return row.map(csvCell).join(";");
        })
        .join("\r\n") +
      "\r\n"
    );
  }

  // ------------------------------------------------------------------ cliente de la API
  function ApiFail(kind, status, message) {
    var e = new Error(message);
    e.name = "ApiFail";
    e.kind = kind; // "timeout" | "network" | "http"
    e.status = status; // código HTTP (solo kind === "http")
    return e;
  }

  function createApi(baseUrl, fetchImpl) {
    var base = String(baseUrl || "").replace(/\/+$/, "");
    var doFetch =
      fetchImpl ||
      function () {
        return fetch.apply(null, arguments);
      };

    function request(path, options, timeoutMs) {
      var controller =
        typeof AbortController !== "undefined" ? new AbortController() : null;
      var timer = null;
      var opts = Object.assign({}, options || {});
      if (controller) {
        opts.signal = controller.signal;
        timer = setTimeout(function () {
          controller.abort();
        }, timeoutMs || 30000);
      }
      return doFetch(base + path, opts).then(
        function (res) {
          if (timer) clearTimeout(timer);
          return res.text().then(function (text) {
            var data = null;
            try {
              data = text ? JSON.parse(text) : null;
            } catch (e) {
              data = null;
            }
            if (!res.ok)
              throw ApiFail(
                "http",
                res.status,
                apiErrorMessage(res.status, data),
              );
            return data;
          });
        },
        function (err) {
          if (timer) clearTimeout(timer);
          if (err && err.name === "AbortError")
            throw ApiFail(
              "timeout",
              0,
              "El servidor tardó demasiado en responder. Intenta de nuevo.",
            );
          throw ApiFail(
            "network",
            0,
            "No se pudo contactar el servidor. Revisa tu conexión y espera unos segundos.",
          );
        },
      );
    }

    return {
      base: base,
      health: function () {
        return request("/health", { method: "GET" }, 8000);
      },
      summary: function () {
        return request("/api/v1/receipts/summary", { method: "GET" }, 30000);
      },
      extract: function (blob, filename) {
        var form = new FormData();
        form.append("file", blob, filename || "recibo.jpg"); // sin Content-Type manual: el navegador agrega el boundary
        return request(
          "/api/v1/receipts/extract",
          { method: "POST", body: form },
          150000,
        );
      },
      save: function (payload) {
        return request(
          "/api/v1/receipts",
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
          },
          30000,
        );
      },
    };
  }

  /**
   * Despierta el backend (Render gratis duerme tras ~15 min): consulta /health hasta que responda.
   * onState("wait" | "ok" | "down", texto). Devuelve una promesa que resuelve true/false.
   */
  function waitForApi(api, onState, opts) {
    var o = Object.assign({ intervalMs: 3000, maxMs: 120000 }, opts || {});
    var started = Date.now();
    onState("wait", "Conectando con el servidor…");
    function attempt() {
      return api.health().then(
        function () {
          onState("ok", "Servidor listo");
          return true;
        },
        function () {
          var elapsed = Date.now() - started;
          if (elapsed >= o.maxMs) {
            onState(
              "down",
              "Sin conexión con el servidor (toca para reintentar)",
            );
            return false;
          }
          onState(
            "wait",
            "Despertando el servidor… puede tardar hasta 1 minuto",
          );
          return new Promise(function (r) {
            setTimeout(r, o.intervalMs);
          }).then(attempt);
        },
      );
    }
    return attempt();
  }

  // ------------------------------------------------------------------ utilidades de DOM (solo navegador)
  function getConfig() {
    var el =
      typeof document !== "undefined" && document.getElementById("app-config");
    try {
      return el ? JSON.parse(el.textContent) : {};
    } catch (e) {
      return {};
    }
  }

  function setStatus(state, text) {
    var box = document.getElementById("api-status");
    if (!box) return;
    box.className = "status status--" + state;
    document.getElementById("api-status-text").textContent = text;
  }

  function toast(message, type) {
    var host = document.getElementById("toasts");
    if (!host) return;
    var el = document.createElement("div");
    el.className = "toast toast--" + (type || "info");
    el.textContent = message; // textContent: nunca se interpreta HTML del servidor
    host.appendChild(el);
    setTimeout(function () {
      el.classList.add("is-leaving");
    }, 3800);
    setTimeout(function () {
      el.remove();
    }, 4300);
  }

  return {
    formatCOP: formatCOP,
    formatAmountField: formatAmountField,
    parseAmount: parseAmount,
    todayISO: todayISO,
    addDaysISO: addDaysISO,
    scaleToFit: scaleToFit,
    confidenceLevel: confidenceLevel,
    validateReceipt: validateReceipt,
    cameraErrorMessage: cameraErrorMessage,
    apiErrorMessage: apiErrorMessage,
    buildCsv: buildCsv,
    createApi: createApi,
    waitForApi: waitForApi,
    getConfig: getConfig,
    setStatus: setStatus,
    toast: toast,
  };
});
