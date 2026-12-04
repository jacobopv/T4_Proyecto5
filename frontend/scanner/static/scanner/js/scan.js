/**
 * scan.js — pantalla principal: cámara (getUserMedia) -> canvas -> POST /extract -> formulario -> POST /receipts.
 */
(function () {
  "use strict";
  var L = window.ScannerLib;
  var config = L.getConfig();
  var api = L.createApi(config.apiUrl);
  var MAX_SIDE = 1600; // px del lado mayor que se envía al servidor
  var JPEG_QUALITY = 0.9;

  var $ = function (id) {
    return document.getElementById(id);
  };
  var el = {
    video: $("video"),
    canvas: $("canvas"),
    captureWrap: $("capture-wrap"),
    placeholder: $("cam-placeholder"),
    guide: $("cam-guide"),
    busy: $("busy"),
    busyText: $("busy-text"),
    start: $("btn-start"),
    capture: $("btn-capture"),
    sw: $("btn-switch"),
    stop: $("btn-stop"),
    file: $("file-input"),
    message: $("cam-message"),
    form: $("receipt-form"),
    merchant: $("f-merchant"),
    date: $("f-date"),
    total: $("f-total"),
    approve: $("btn-approve"),
    reset: $("btn-reset"),
    rawLines: $("raw-lines"),
    conf: $("confidence"),
    confValue: $("confidence-value"),
    confBar: $("confidence-bar"),
    confHint: $("confidence-hint"),
    sumTotal: $("sum-total"),
    sumCount: $("sum-count"),
    sumList: $("sum-list"),
    sumEmpty: $("sum-empty"),
    statusBox: $("api-status"),
  };

  var stream = null;
  var busy = false;
  var apiReady = false;

  // ------------------------------------------------------------------ mensajes
  function showMessage(text) {
    el.message.textContent = text || "";
    el.message.hidden = !text;
  }

  function setBusy(on, text) {
    busy = on;
    el.busy.hidden = !on;
    if (text) el.busyText.textContent = text;
    el.capture.disabled = on || !stream;
    el.start.disabled = on;
    el.file.disabled = on;
    el.approve.disabled = on || el.approve.dataset.locked === "1";
  }

  // ------------------------------------------------------------------ cámara
  function stopCamera() {
    if (stream)
      stream.getTracks().forEach(function (t) {
        t.stop();
      });
    stream = null;
    el.video.srcObject = null;
    el.video.classList.remove("is-live");
    el.placeholder.hidden = false;
    el.guide.hidden = true;
    el.capture.disabled = true;
    el.sw.hidden = true;
    el.stop.hidden = true;
    el.start.textContent = "Activar cámara";
  }

  function startCamera(deviceId) {
    showMessage("");
    var secure =
      typeof window.isSecureContext === "boolean"
        ? window.isSecureContext
        : true;
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      showMessage(L.cameraErrorMessage(null, false));
      return Promise.resolve();
    }
    if (!secure) {
      showMessage(L.cameraErrorMessage(null, false));
      return Promise.resolve();
    }

    if (stream)
      stream.getTracks().forEach(function (t) {
        t.stop();
      });
    var video = { width: { ideal: 1920 }, height: { ideal: 1080 } };
    if (deviceId) video.deviceId = { exact: deviceId };
    else video.facingMode = { ideal: "environment" }; // cámara trasera en celulares

    return navigator.mediaDevices
      .getUserMedia({ audio: false, video: video })
      .then(function (s) {
        stream = s;
        el.video.srcObject = s;
        return el.video.play().catch(function () {
          /* autoplay bloqueado: el usuario ya hizo clic */
        });
      })
      .then(function () {
        el.video.classList.add("is-live");
        el.placeholder.hidden = true;
        el.guide.hidden = false;
        el.capture.disabled = busy;
        el.stop.hidden = false;
        el.start.textContent = "Reiniciar cámara";
        return navigator.mediaDevices.enumerateDevices();
      })
      .then(function (devices) {
        var cams = devices.filter(function (d) {
          return d.kind === "videoinput";
        });
        el.sw.hidden = cams.length < 2;
        el.sw._cams = cams;
      })
      .catch(function (err) {
        stopCamera();
        showMessage(L.cameraErrorMessage(err, secure));
      });
  }

  function switchCamera() {
    var cams = el.sw._cams || [];
    if (cams.length < 2 || !stream) return;
    var current = stream.getVideoTracks()[0].getSettings().deviceId;
    var idx = cams.findIndex(function (c) {
      return c.deviceId === current;
    });
    var next = cams[(idx + 1) % cams.length];
    startCamera(next.deviceId);
  }

  // ------------------------------------------------------------------ captura -> Blob JPEG
  function drawToCanvas(source, w, h) {
    var size = L.scaleToFit(w, h, MAX_SIDE);
    el.canvas.width = size.width;
    el.canvas.height = size.height;
    el.canvas.getContext("2d").drawImage(source, 0, 0, size.width, size.height);
  }

  function canvasToBlob() {
    return new Promise(function (resolve, reject) {
      el.canvas.toBlob(
        function (b) {
          b ? resolve(b) : reject(new Error("toBlob"));
        },
        "image/jpeg",
        JPEG_QUALITY,
      );
    });
  }

  function captureFromVideo() {
    if (!stream || !el.video.videoWidth) {
      showMessage("La cámara aún no está lista. Espera un segundo.");
      return;
    }
    drawToCanvas(el.video, el.video.videoWidth, el.video.videoHeight);
    canvasToBlob().then(digitize, function () {
      showMessage("No se pudo capturar la imagen. Intenta de nuevo.");
    });
  }

  function loadImageFile(file) {
    // createImageBitmap respeta la orientación EXIF de las fotos del celular
    if (window.createImageBitmap) {
      return createImageBitmap(file, { imageOrientation: "from-image" }).then(
        function (bmp) {
          drawToCanvas(bmp, bmp.width, bmp.height);
        },
      );
    }
    return new Promise(function (resolve, reject) {
      var img = new Image();
      var url = URL.createObjectURL(file);
      img.onload = function () {
        drawToCanvas(img, img.naturalWidth, img.naturalHeight);
        URL.revokeObjectURL(url);
        resolve();
      };
      img.onerror = function () {
        URL.revokeObjectURL(url);
        reject(new Error("decode"));
      };
      img.src = url;
    });
  }

  function onFileChosen() {
    var file = el.file.files && el.file.files[0];
    el.file.value = "";
    if (!file) return;
    showMessage("");
    loadImageFile(file)
      .then(canvasToBlob)
      .then(digitize)
      .catch(function () {
        showMessage(
          "No se pudo leer esa imagen. Usa una foto JPG, PNG o WebP.",
        );
      });
  }

  // ------------------------------------------------------------------ extracción
  function digitize(blob) {
    if (busy) return;
    showMessage("");
    el.captureWrap.hidden = false;
    setBusy(true, "Leyendo el recibo…");
    var slow = setTimeout(function () {
      el.busyText.textContent =
        "El servidor se está despertando, puede tardar hasta un minuto…";
    }, 8000);

    api
      .extract(blob, "recibo.jpg")
      .then(function (data) {
        fillForm(data);
        L.toast(
          data.merchant && data.date && data.total_amount
            ? "Recibo leído. Revisa los datos."
            : "Lectura parcial: completa los campos vacíos.",
          "info",
        );
      })
      .catch(function (err) {
        showMessage(err.message || "No se pudo procesar la imagen.");
        if (err.kind === "network") checkApi();
      })
      .then(function () {
        clearTimeout(slow);
        setBusy(false);
      });
  }

  function markField(input, missing) {
    input.classList.toggle("is-missing", missing);
  }

  function fillForm(data) {
    el.merchant.value = data.merchant || "";
    el.date.value = data.date || "";
    el.total.value = L.formatAmountField(data.total_amount);
    markField(el.merchant, !data.merchant);
    markField(el.date, !data.date);
    markField(el.total, !data.total_amount);
    clearErrors();

    var c = L.confidenceLevel(data.confidence);
    el.conf.hidden = false;
    el.conf.dataset.level = c.level;
    el.confValue.textContent = c.pct + "%";
    el.confBar.style.width = c.pct + "%";
    el.confHint.textContent = c.hint;

    el.rawLines.hidden = false;
    el.rawLines.textContent =
      "El OCR detectó " + data.raw_text_lines + " líneas de texto.";
    el.approve.dataset.locked = "0";
    el.approve.disabled = false;
    el.merchant.focus({ preventScroll: false });
  }

  // ------------------------------------------------------------------ formulario
  function clearErrors() {
    ["merchant", "date", "total"].forEach(function (k) {
      var err = $("e-" + k);
      if (err) err.textContent = "";
    });
  }

  function resetForm() {
    el.form.reset();
    [el.merchant, el.date, el.total].forEach(function (i) {
      markField(i, false);
    });
    clearErrors();
    el.conf.hidden = true;
    el.rawLines.hidden = true;
    el.captureWrap.hidden = true;
    el.approve.dataset.locked = "1"; // sin datos no se puede aprobar (setBusy(false) respeta este bloqueo)
    el.approve.disabled = true;
  }

  function onSubmit(event) {
    event.preventDefault();
    if (busy) return;
    var result = L.validateReceipt({
      merchant: el.merchant.value,
      date: el.date.value,
      total: el.total.value,
    });
    clearErrors();
    if (!result.ok) {
      Object.keys(result.errors).forEach(function (k) {
        $("e-" + k).textContent = result.errors[k];
      });
      var first = { merchant: el.merchant, date: el.date, total: el.total }[
        Object.keys(result.errors)[0]
      ];
      if (first) first.focus();
      return;
    }
    setBusy(true, "Guardando en el reporte…");
    api
      .save(result.values)
      .then(function (saved) {
        L.toast(
          "Sumado al reporte: " +
            saved.merchant +
            " · " +
            L.formatCOP(saved.total_amount),
          "success",
        );
        resetForm();
        return refreshSummary();
      })
      .catch(function (err) {
        showMessage(err.message);
        L.toast("No se pudo guardar el recibo.", "error");
      })
      .then(function () {
        setBusy(false);
      });
  }

  // ------------------------------------------------------------------ panel de gastos
  function renderSummary(data) {
    el.sumTotal.textContent = L.formatCOP(data.total_amount);
    el.sumCount.textContent = data.count;
    el.sumList.textContent = "";
    data.receipts.slice(0, 5).forEach(function (r) {
      var li = document.createElement("li");
      var name = document.createElement("span");
      name.textContent = r.merchant;
      var amount = document.createElement("strong");
      amount.textContent = L.formatCOP(r.total_amount);
      li.appendChild(name);
      li.appendChild(amount);
      el.sumList.appendChild(li);
    });
    el.sumEmpty.hidden = data.receipts.length > 0;
  }

  function refreshSummary() {
    return api
      .summary()
      .then(renderSummary)
      .catch(function () {
        /* el panel simplemente no se actualiza */
      });
  }

  // ------------------------------------------------------------------ estado del servidor
  function checkApi() {
    apiReady = false;
    return L.waitForApi(api, L.setStatus).then(function (ok) {
      apiReady = ok;
      if (ok) refreshSummary();
    });
  }

  // ------------------------------------------------------------------ eventos
  el.start.addEventListener("click", function () {
    startCamera();
  });
  el.stop.addEventListener("click", stopCamera);
  el.sw.addEventListener("click", switchCamera);
  el.capture.addEventListener("click", captureFromVideo);
  el.file.addEventListener("change", onFileChosen);
  el.form.addEventListener("submit", onSubmit);
  el.reset.addEventListener("click", resetForm);
  [el.merchant, el.date, el.total].forEach(function (i) {
    i.addEventListener("input", function () {
      markField(i, false);
      el.approve.dataset.locked = "0";
      el.approve.disabled = busy;
    });
  });
  el.statusBox.addEventListener("click", function () {
    if (!apiReady) checkApi();
  });
  window.addEventListener("pagehide", stopCamera);

  el.approve.dataset.locked = "1"; // se desbloquea al autocompletar o al escribir a mano

  // fecha máxima = hoy + 1 (igual que el backend)
  el.date.max = L.addDaysISO(L.todayISO(), 1);
  checkApi();
})();
