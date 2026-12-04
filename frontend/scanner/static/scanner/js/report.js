/**
 * report.js — reporte de gastos. Django ya entrega la tabla armada; este script la mantiene al día
 * desde el navegador (botón «Actualizar»), reintenta si el servidor estaba dormido y genera el CSV.
 */
(function () {
  "use strict";
  var L = window.ScannerLib;
  var api = L.createApi(L.getConfig().apiUrl);
  var $ = function (id) {
    return document.getElementById(id);
  };

  var report = $("report");
  var current = null;
  try {
    current = JSON.parse($("initial-summary").textContent);
  } catch (e) {
    current = null;
  }

  function formatDate(iso) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso || "");
    return m ? m[3] + "/" + m[2] + "/" + m[1] : iso || "—";
  }

  function cell(text, className) {
    var td = document.createElement("td");
    td.textContent = text;
    if (className) td.className = className;
    return td;
  }

  function render(data) {
    current = data;
    $("r-total").textContent = L.formatCOP(data.total_amount);
    $("r-count").textContent = data.count;
    var body = $("r-body");
    body.textContent = "";
    data.receipts.forEach(function (r) {
      var tr = document.createElement("tr");
      tr.appendChild(cell(r.id));
      tr.appendChild(cell(r.merchant));
      tr.appendChild(cell(formatDate(r.date)));
      tr.appendChild(cell(L.formatCOP(r.total_amount), "num"));
      body.appendChild(tr);
    });
    $("r-empty").hidden = data.receipts.length > 0;
    $("r-error").hidden = true;
  }

  function refresh() {
    var btn = $("btn-refresh");
    btn.disabled = true;
    btn.textContent = "Actualizando…";
    return api
      .summary()
      .then(render)
      .catch(function (err) {
        var box = $("r-error");
        box.textContent = err.message;
        box.hidden = false;
      })
      .then(function () {
        btn.disabled = false;
        btn.textContent = "Actualizar";
      });
  }

  function downloadCsv() {
    if (!current || !current.receipts.length) {
      L.toast("No hay recibos para exportar.", "info");
      return;
    }
    var blob = new Blob([L.buildCsv(current.receipts)], {
      type: "text/csv;charset=utf-8",
    });
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url;
    a.download = "reporte-gastos-" + L.todayISO() + ".csv";
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(function () {
      URL.revokeObjectURL(url);
    }, 1000);
  }

  $("btn-refresh").addEventListener("click", refresh);
  $("btn-csv").addEventListener("click", downloadCsv);

  // Si Django no pudo hablar con el backend (estaba dormido), esperar a que despierte y cargar desde aquí.
  if (report.dataset.needsClient === "1") {
    L.waitForApi(api, L.setStatus, { maxMs: 120000 }).then(function (ok) {
      if (ok) refresh();
    });
  } else {
    L.waitForApi(api, L.setStatus, { maxMs: 30000 });
  }
})();
