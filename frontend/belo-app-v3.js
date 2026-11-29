// belo · UC-01 Flota & Anticipos — JS v3 (Identidad oficial belo.app + DeepSeek + Sol Promitierra + Mapbox)

const MAPBOX_PUBLIC_TOKEN =
  (window.__APP_CONFIG__ && window.__APP_CONFIG__.MAPBOX_PUBLIC_TOKEN) || "";

const CHECKPOINTS = {
  origen: { label: "Bogotá · Puente Aranda", coords: [-74.1155, 4.6285], radiusKm: 0 },
  puerto_triunfo: { label: "Puerto Triunfo · Parada Logística", coords: [-74.7375, 5.9011], radiusKm: 8.0 },
  medellin_mayorista: { label: "Medellín · Central Mayorista", coords: [-75.5906, 6.1856], radiusKm: 10.0 },
};

let appState = null;
let selectedRequestId = null;
let activeView = "conductor";
let currentTheme = "light";
let currentDriver = { name: "Carlos R.", belotag: "@conductor_demo_01", email: "carlos@flota.co" };
let currentGpsCoords = [-74.742, 5.899];
let currentCheckpointHint = "puerto_triunfo";
let map = null;
let driverMarker = null;
let driverPopup = null;
let routeBounds = null;
let routeFlowAnimId = null;
let is3DView = false;
let currentAudio = null;

// Grabación de voz (Sol WebSocket + fallback Web Speech API)
let isRecording = false;
let solWs = null;
let audioCtx = null;
let mediaStream = null;
let scriptNode = null;
let browserRec = null;

function formatColt(val) {
  const num = Number(val || 0);
  return `${Math.round(num).toLocaleString("es-CO")} COLt`;
}

function createCirclePolygon([lon, lat], radiusKm, steps = 64) {
  const coords = [];
  const latRad = (lat * Math.PI) / 180;
  const dLat = radiusKm / 110.574;
  const dLon = radiusKm / (111.32 * Math.cos(latRad));
  for (let i = 0; i <= steps; i++) {
    const theta = (i / steps) * 2 * Math.PI;
    coords.push([lon + dLon * Math.cos(theta), lat + dLat * Math.sin(theta)]);
  }
  return {
    type: "Feature",
    properties: { radiusKm },
    geometry: { type: "Polygon", coordinates: [coords] },
  };
}

async function apiJson(url, method = "GET", body = null) {
  const opts = { method, headers: { "Content-Type": "application/json" } };
  if (body !== null) opts.body = JSON.stringify(body);
  const resp = await fetch(url, opts);
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    throw new Error(data.detail || `Error HTTP ${resp.status}`);
  }
  return data;
}

async function speakWithSol(text) {
  if (!text) return;
  if (currentAudio) {
    currentAudio.pause();
    currentAudio = null;
  }
  try {
    const resp = await fetch("/api/sol/speech", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, speed: 1.05 }),
    });
    if (!resp.ok) throw new Error(`Sol TTS HTTP ${resp.status}`);
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    currentAudio = new Audio(url);
    currentAudio.play().catch(() => {});
  } catch {
    if ("speechSynthesis" in window) {
      window.speechSynthesis.cancel();
      const utter = new SpeechSynthesisUtterance(text);
      utter.lang = "es-CO";
      window.speechSynthesis.speak(utter);
    }
  }
}

function downsampleTo16k(float32Array, inputRate) {
  if (inputRate === 16000) return float32Array;
  const ratio = inputRate / 16000;
  const newLength = Math.round(float32Array.length / ratio);
  const result = new Float32Array(newLength);
  let offsetResult = 0;
  let offsetBuffer = 0;
  while (offsetResult < result.length) {
    const nextOffsetBuffer = Math.round((offsetResult + 1) * ratio);
    let accum = 0;
    let count = 0;
    for (let i = offsetBuffer; i < nextOffsetBuffer && i < float32Array.length; i++) {
      accum += float32Array[i];
      count++;
    }
    result[offsetResult] = count ? accum / count : 0;
    offsetResult++;
    offsetBuffer = nextOffsetBuffer;
  }
  return result;
}

function floatToPcm16(float32Array) {
  const buffer = new ArrayBuffer(float32Array.length * 2);
  const view = new DataView(buffer);
  for (let i = 0; i < float32Array.length; i++) {
    const s = Math.max(-1, Math.min(1, float32Array[i]));
    view.setInt16(i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }
  return buffer;
}

function setVoiceUi(recording, hint) {
  isRecording = recording;
  const btn = document.getElementById("btn-voice-sol");
  const label = document.getElementById("btn-voice-label");
  const hintEl = document.getElementById("voice-hint");
  btn.classList.toggle("recording", recording);
  label.textContent = recording ? "Detener grabación" : "Hablar con belo (Sol Promitierra)";
  if (hint) hintEl.textContent = hint;
}

async function stopVoiceRecording() {
  if (solWs) {
    try {
      if (solWs.readyState === WebSocket.OPEN) {
        solWs.send(JSON.stringify({ type: "stop" }));
      }
      solWs.close();
    } catch {}
    solWs = null;
  }
  if (scriptNode) {
    scriptNode.disconnect();
    scriptNode = null;
  }
  if (audioCtx) {
    audioCtx.close().catch(() => {});
    audioCtx = null;
  }
  if (mediaStream) {
    mediaStream.getTracks().forEach((t) => t.stop());
    mediaStream = null;
  }
  if (browserRec) {
    try { browserRec.stop(); } catch {}
    browserRec = null;
  }
  setVoiceUi(false, "Transcripción lista · pulsa Continuar >");
}

function startBrowserSpeechFallback() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {
    setVoiceUi(false, "Usa los botones rápidos o escribe abajo.");
    return;
  }
  browserRec = new SR();
  browserRec.lang = "es-CO";
  browserRec.interimResults = true;
  browserRec.onresult = (event) => {
    const transcript = Array.from(event.results).map((r) => r[0].transcript).join(" ");
    document.getElementById("conductor-input").value = transcript;
  };
  browserRec.onerror = () => stopVoiceRecording();
  browserRec.onend = () => {
    if (isRecording) stopVoiceRecording();
  };
  browserRec.start();
  setVoiceUi(true, "Escuchando en español...");
}

async function toggleVoiceRecording() {
  if (isRecording) {
    await stopVoiceRecording();
    return;
  }
  const inputEl = document.getElementById("conductor-input");
  setVoiceUi(true, "Conectando micrófono con Sol Promitierra...");
  try {
    const session = await apiJson("/api/sol/live-sessions", "POST", { language: "es" });
    mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true });
    audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const source = audioCtx.createMediaStreamSource(mediaStream);
    scriptNode = audioCtx.createScriptProcessor(4096, 1, 1);

    solWs = new WebSocket(session.url);
    solWs.binaryType = "arraybuffer";
    solWs.onopen = () => {
      solWs.send(JSON.stringify({ type: "start", token: session.token }));
    };
    solWs.onmessage = (evt) => {
      try {
        const msg = JSON.parse(evt.data);
        if (msg.type === "ready") {
          setVoiceUi(true, "Escuchando en vivo con Sol Promitierra...");
        } else if (msg.type === "transcript" && typeof msg.text === "string") {
          inputEl.value = msg.text;
        } else if (msg.type === "completed" && typeof msg.text === "string") {
          inputEl.value = msg.text;
          stopVoiceRecording();
        }
      } catch {}
    };
    solWs.onerror = () => {
      stopVoiceRecording();
      startBrowserSpeechFallback();
    };
    scriptNode.onaudioprocess = (e) => {
      if (!solWs || solWs.readyState !== WebSocket.OPEN) return;
      const samples = e.inputBuffer.getChannelData(0);
      const down = downsampleTo16k(samples, audioCtx.sampleRate);
      solWs.send(floatToPcm16(down));
    };
    source.connect(scriptNode);
    scriptNode.connect(audioCtx.destination);
  } catch {
    await stopVoiceRecording();
    startBrowserSpeechFallback();
  }
}

function getActiveRequest() {
  if (!appState || !appState.pending_requests.length) return null;
  const found = appState.pending_requests.find((r) => r.request_id === selectedRequestId);
  return found || appState.pending_requests[0];
}

function renderConductorView() {
  if (!appState) return;
  const driverObj =
    appState.drivers.find((d) => d.belotag === currentDriver.belotag) || appState.drivers[0];
  if (driverObj) currentDriver = driverObj;

  document.getElementById("drv-name").textContent = currentDriver.name;
  document.getElementById("drv-tag").textContent = `${currentDriver.belotag} · Gratis en belo`;
  document.getElementById("drv-trip").textContent = currentDriver.trip_id || "VIAJE-BOG-MED-042";
  document.getElementById("drv-balance").textContent = formatColt(currentDriver.balance_colt || 0);
  document.getElementById("drv-gps-readout").textContent = `GPS: ${currentGpsCoords[0].toFixed(
    4
  )}, ${currentGpsCoords[1].toFixed(4)}`;

  const latestMine =
    appState.pending_requests.find((r) => r.driver_belotag === currentDriver.belotag) ||
    appState.pending_requests[0];
  if (!latestMine) return;

  const pillMap = {
    pending_approval: ["Pendiente Admin", "pill-wait"],
    confirmed: ["Aprobado · Pagado", "pill-ok"],
    rejected: ["Rechazado", "pill-err"],
    blocked_geofence: ["Bloqueado por GPS", "pill-err"],
    blocked_cap: ["Tope excedido", "pill-err"],
  };
  const [pText, pCls] = pillMap[latestMine.status] || [latestMine.status, "pill-wait"];
  document.getElementById("drv-req-header").innerHTML = `
    <strong style="font-size: 17px">${formatColt(latestMine.amount_colt)} · ${
    latestMine.checkpoint_label
  }</strong>
    <span class="pill ${pCls}">${pText}</span>
  `;
  document.getElementById("drv-req-explanation").textContent = latestMine.explanation_es;
  document.getElementById("drv-req-meta").textContent = `Motor: ${latestMine.intent_source} · ${
    latestMine.tx_id ? "tx_id: " + latestMine.tx_id : "id: " + latestMine.request_id
  }`;
}

function renderAdminView() {
  if (!appState) return;
  document.getElementById("admin-fleet-balance").textContent = formatColt(
    appState.fleet_balance_colt
  );
  document.getElementById("policy-code").textContent = appState.policy_yaml;
  document.getElementById("drivers-code").textContent = JSON.stringify(
    appState.drivers,
    null,
    2
  );

  const pendingCount = appState.pending_requests.filter(
    (r) => r.status === "pending_approval"
  ).length;
  const badge = document.getElementById("pending-count-badge");
  badge.hidden = pendingCount === 0;
  badge.textContent = String(pendingCount);

  // Selector de solicitudes estilo .feature-card de belo.app
  const pillsEl = document.getElementById("request-pills");
  pillsEl.innerHTML = "";
  const activeReq = getActiveRequest();
  appState.pending_requests.slice(0, 4).forEach((req) => {
    const b = document.createElement("button");
    b.type = "button";
    const isAct = activeReq && activeReq.request_id === req.request_id;
    b.className = `feature-card ${isAct ? "active" : ""}`;
    const icon =
      req.status === "confirmed" ? "✅" : req.status === "pending_approval" ? "⏳" : "⛔";
    b.innerHTML = `<span class="fc-icon">${icon}</span><span>${formatColt(
      req.amount_colt
    )} · ${req.driver_name}</span>`;
    b.addEventListener("click", () => {
      selectedRequestId = req.request_id;
      renderAdminView();
      syncMapWithRequest(req, true);
    });
    pillsEl.appendChild(b);
  });

  if (activeReq) {
    document.getElementById("explain-actor").textContent = `${activeReq.driver_name} (${activeReq.driver_belotag})`;
    document.getElementById("explain-cue").textContent =
      activeReq.action === "liquidacion_final"
        ? "Liquidación final del viaje con gastos verificados (UC-01b)."
        : "El conductor solicita este anticipo en ruta por $belotag.";

    const badgeEl = document.getElementById("explain-badge");
    const barFill = document.getElementById("explain-bar-fill");
    if (activeReq.status === "confirmed") {
      badgeEl.className = "pill pill-ok";
      badgeEl.textContent = `Confirmado · ${activeReq.tx_id}`;
      barFill.className = "bar-fill ok";
    } else if (activeReq.status === "pending_approval") {
      badgeEl.className = "pill pill-ok";
      badgeEl.textContent = "Geocerca verificada · Listo para aprobar";
      barFill.className = "bar-fill";
    } else {
      badgeEl.className = "pill pill-err";
      badgeEl.textContent =
        activeReq.status === "rejected" ? "Rechazado por Admin" : "Bloqueado por geocerca GPS";
      barFill.className = "bar-fill err";
    }

    document.getElementById("kv-amount").textContent = formatColt(activeReq.amount_colt);
    document.getElementById("kv-distance").textContent = `${activeReq.distance_km} km`;
    document.getElementById("kv-radius").textContent = `Máx ${activeReq.radius_km} km`;
    document.getElementById("kv-rule").textContent = `${activeReq.rule_applied} · ${activeReq.intent_source}`;
    document.getElementById("explain-summary").textContent = activeReq.explanation_es;

    const bdEl = document.getElementById("uc01b-breakdown");
    if (activeReq.breakdown) {
      const b = activeReq.breakdown;
      bdEl.hidden = false;
      bdEl.innerHTML = `
        <div class="tx-row">
          <div><div>Anticipo inicial emitido</div><div class="tx-meta">Apertura de viaje</div></div>
          <div class="tx-amt-neg">${formatColt(b.anticipo_inicial)}</div>
        </div>
        <div class="tx-row">
          <div><div>Gastos deducibles (Hosp + Transp + Alim)</div><div class="tx-meta">No deducible: ${formatColt(b.exceso_no_deducible)}</div></div>
          <div class="tx-amt-pos">${formatColt(b.deducibles_total)}</div>
        </div>
        <div class="tx-row">
          <div><div><strong>Giro final a liquidar por $belotag</strong></div><div class="tx-meta">Cálculo puro Decimal</div></div>
          <div class="tx-amt-pos">${formatColt(b.giro_final)}</div>
        </div>
      `;
    } else {
      bdEl.hidden = true;
    }

    const approveBtn = document.getElementById("btn-approve");
    const rejectBtn = document.getElementById("btn-reject");
    approveBtn.disabled =
      activeReq.status !== "pending_approval" && activeReq.status !== "confirmed";
    approveBtn.textContent =
      activeReq.status === "confirmed"
        ? "Re-probar idempotencia >"
        : activeReq.status === "pending_approval"
        ? "Aprobar giro con belo >"
        : "Desembolso bloqueado por política";
    rejectBtn.disabled = activeReq.status !== "pending_approval";

    document.getElementById("hud-driver-name").textContent = activeReq.driver_name;
    syncMapWithRequest(activeReq, false);
  }

  // Auditoría estilo .bp-tx-row de belo.app
  const auditEl = document.getElementById("audit-list");
  auditEl.innerHTML = appState.audit_log
    .slice()
    .reverse()
    .map(
      (entry) => `
      <div class="bp-tx-row">
        <div>
          <strong style="color: var(--belo-ink)">${entry.action}</strong>
          <div class="tx-meta">${entry.detail} (${entry.time})</div>
        </div>
        <span class="pill ${
          entry.tag_type === "ok"
            ? "pill-ok"
            : entry.tag_type === "block"
            ? "pill-err"
            : "pill-wait"
        }">${entry.status}</span>
      </div>`
    )
    .join("");
}

const TRUCK_SVG = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 17h4V5H2v12h3"/><path d="M20 17h2v-3.34a4 4 0 0 0-1.17-2.83L19 9h-5v8h1"/><circle cx="7.5" cy="17.5" r="2.5"/><circle cx="17.5" cy="17.5" r="2.5"/></svg>`;

function buildDriverPopupHtml(req) {
  const statusLabel =
    req.status === "confirmed"
      ? "✅ Giro confirmado"
      : req.status === "pending_approval"
      ? "⏳ Geocerca verificada"
      : "⛔ Fuera de geocerca / bloqueado";
  return `
    <div class="belo-popup-title">${req.driver_name}</div>
    <div class="belo-popup-tag">${req.driver_belotag} · ${formatColt(req.amount_colt)}</div>
    <div class="belo-popup-meta">
      ${statusLabel}<br/>
      Distancia a ${req.checkpoint_label}: <strong>${req.distance_km} km</strong> (máx ${req.radius_km} km)
    </div>
  `;
}

function syncMapWithRequest(req, fly) {
  if (!map || !req) return;
  const coords = req.gps_coords;
  const isOk = req.status === "pending_approval" || req.status === "confirmed";
  if (!driverPopup) {
    driverPopup = new mapboxgl.Popup({ offset: 22, closeButton: true });
  }
  driverPopup.setHTML(buildDriverPopupHtml(req));

  if (!driverMarker) {
    const el = document.createElement("div");
    el.className = `driver-marker ${isOk ? "status-ok" : "status-blocked"}`;
    el.innerHTML = TRUCK_SVG;
    driverMarker = new mapboxgl.Marker({ element: el })
      .setLngLat(coords)
      .setPopup(driverPopup)
      .addTo(map);
  } else {
    driverMarker.getElement().className = `driver-marker ${isOk ? "status-ok" : "status-blocked"}`;
    driverMarker.setLngLat(coords);
  }
  if (fly) {
    map.flyTo({
      center: coords,
      zoom: isOk ? 10.6 : 8.8,
      pitch: is3DView ? 48 : 22,
      bearing: is3DView ? -14 : 0,
      speed: 1.2,
    });
  }
}

function fitRouteBounds() {
  if (!map || !routeBounds) return;
  const isMobile = window.innerWidth < 600;
  map.fitBounds(routeBounds, {
    padding: isMobile ? { top: 56, bottom: 56, left: 28, right: 28 } : { top: 64, bottom: 56, left: 48, right: 48 },
    pitch: is3DView ? 45 : 18,
    bearing: is3DView ? -12 : 0,
    duration: 900,
  });
}

function applyBeloMapTheme(targetMap, isDark) {
  const style = targetMap.getStyle();
  if (!style || !Array.isArray(style.layers)) return;

  const palette = isDark
    ? {
        bg: "#100824",
        water: "#080416",
        landuse: "#180e36",
        roadMinor: "#24174a",
        roadMajor: "#382470",
        motorway: "#6b42ff",
        building: "#1e1242",
        text: "#f1edfb",
        halo: "#100824",
      }
    : {
        bg: "#f7f5fd",
        water: "#e5ddfb",
        landuse: "#efeafb",
        roadMinor: "#ffffff",
        roadMajor: "#ddd5f5",
        motorway: "#7a5af8",
        building: "#e3dcf8",
        text: "#170b4d",
        halo: "#ffffff",
      };

  style.layers.forEach((layer) => {
    const id = layer.id.toLowerCase();
    try {
      if (layer.type === "background") {
        targetMap.setPaintProperty(layer.id, "background-color", palette.bg);
      } else if (layer.type === "fill") {
        if (id.includes("water")) {
          targetMap.setPaintProperty(layer.id, "fill-color", palette.water);
        } else if (id.includes("building")) {
          targetMap.setPaintProperty(layer.id, "fill-color", palette.building);
          targetMap.setPaintProperty(layer.id, "fill-opacity", 0.65);
        } else if (id.includes("land") || id.includes("park") || id.includes("national")) {
          targetMap.setPaintProperty(layer.id, "fill-color", palette.landuse);
        }
      } else if (layer.type === "line" && !id.startsWith("uc01-")) {
        if (id.includes("motorway") || id.includes("trunk")) {
          targetMap.setPaintProperty(layer.id, "line-color", palette.motorway);
        } else if (id.includes("road") || id.includes("street") || id.includes("bridge")) {
          targetMap.setPaintProperty(
            layer.id,
            "line-color",
            id.includes("primary") || id.includes("secondary") ? palette.roadMajor : palette.roadMinor
          );
        }
      } else if (layer.type === "symbol" && layer.layout && layer.layout["text-field"]) {
        targetMap.setPaintProperty(layer.id, "text-color", palette.text);
        targetMap.setPaintProperty(layer.id, "text-halo-color", palette.halo);
      }
    } catch {}
  });
}

function startRouteFlowAnimation() {
  if (routeFlowAnimId) cancelAnimationFrame(routeFlowAnimId);
  const dashSeq = [
    [0, 4, 3],
    [0.5, 4, 2.5],
    [1, 4, 2],
    [1.5, 4, 1.5],
    [2, 4, 1],
    [2.5, 4, 0.5],
    [3, 4, 0],
    [0, 0.5, 3, 3.5],
    [0, 1, 3, 3],
    [0, 1.5, 3, 2.5],
    [0, 2, 3, 2],
    [0, 2.5, 3, 1.5],
    [0, 3, 3, 1],
    [0, 3.5, 3, 0.5],
  ];
  let step = 0;
  let lastTs = 0;
  function animate(ts) {
    if (map && map.getLayer("uc01-route-flow")) {
      if (ts - lastTs > 90) {
        step = (step + 1) % dashSeq.length;
        try {
          map.setPaintProperty("uc01-route-flow", "line-dasharray", dashSeq[step]);
        } catch {}
        lastTs = ts;
      }
    }
    routeFlowAnimId = requestAnimationFrame(animate);
  }
  routeFlowAnimId = requestAnimationFrame(animate);
}

function switchView(role) {
  activeView = role;
  document.getElementById("view-conductor").hidden = role !== "conductor";
  document.getElementById("view-admin").hidden = role !== "admin";
  document.getElementById("role-btn-conductor").classList.toggle("active", role === "conductor");
  document.getElementById("role-btn-admin").classList.toggle("active", role === "admin");
  if (role === "admin" && map) {
    setTimeout(() => map.resize(), 60);
    const req = getActiveRequest();
    if (req) syncMapWithRequest(req, true);
  }
}

async function refreshState() {
  try {
    appState = await apiJson("/api/state");
    renderConductorView();
    renderAdminView();
  } catch {}
}

async function submitConductorRequest(messageText) {
  const btn = document.getElementById("btn-send-request");
  btn.disabled = true;
  btn.textContent = "Validando geocerca y reglas...";
  try {
    const res = await apiJson("/api/agent/request", "POST", {
      driver_belotag: currentDriver.belotag,
      message: messageText,
      gps_coords: currentGpsCoords,
      checkpoint_hint: currentCheckpointHint,
    });
    appState = res.state;
    if (res.request) {
      selectedRequestId = res.request.request_id;
      document.getElementById("phone-preview-amount").textContent = Number(
        res.request.amount_colt
      ).toLocaleString("es-CO");
      speakWithSol(res.request.explanation_es);
    } else if (res.explanation_es) {
      speakWithSol(res.explanation_es);
    }
    renderConductorView();
    renderAdminView();
  } catch (err) {
    alert(err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "Continuar >";
  }
}

async function decideActiveRequest(approved) {
  const req = getActiveRequest();
  if (!req) return;
  const banner = document.getElementById("status-banner");
  const bannerTxt = document.getElementById("status-banner-text");
  try {
    const res = await apiJson("/api/admin/decide", "POST", {
      request_id: req.request_id,
      approved,
      admin_name: "Dueño de Flota",
    });
    appState = res.state;
    selectedRequestId = res.request.request_id;
    bannerTxt.textContent = res.message;
    banner.hidden = false;
    speakWithSol(res.speech_text);
    renderConductorView();
    renderAdminView();
  } catch (err) {
    bannerTxt.textContent = err.message;
    banner.hidden = false;
  }
}

async function addRouteAndGeofences() {
  applyBeloMapTheme(map, currentTheme === "dark");

  const resp = await fetch("./data/uc01-route.geojson");
  const routeGeojson = await resp.json();

  // Calcular bounds reales del corredor Bogotá -> Medellín
  if (!routeBounds) {
    const b = new mapboxgl.LngLatBounds();
    const feats = routeGeojson.type === "FeatureCollection" ? routeGeojson.features : [routeGeojson];
    feats.forEach((f) => {
      const g = f.geometry || f;
      const pts = g.type === "LineString" ? g.coordinates : g.type === "MultiLineString" ? g.coordinates.flat() : [];
      pts.forEach((pt) => b.extend(pt));
    });
    if (!b.isEmpty()) routeBounds = b;
  }

  if (!map.getSource("uc01-route")) {
    map.addSource("uc01-route", { type: "geojson", data: routeGeojson });
    map.addLayer({
      id: "uc01-route-glow",
      type: "line",
      source: "uc01-route",
      layout: { "line-cap": "round", "line-join": "round" },
      paint: { "line-color": "#5b2fe0", "line-width": 12, "line-opacity": 0.25, "line-blur": 4 },
    });
    map.addLayer({
      id: "uc01-route-line",
      type: "line",
      source: "uc01-route",
      layout: { "line-cap": "round", "line-join": "round" },
      paint: { "line-color": "#5300da", "line-width": 4.5, "line-opacity": 0.95 },
    });
    map.addLayer({
      id: "uc01-route-flow",
      type: "line",
      source: "uc01-route",
      layout: { "line-cap": "round", "line-join": "round" },
      paint: {
        "line-color": "#00ffb2",
        "line-width": 2.4,
        "line-dasharray": [0, 4, 3],
        "line-opacity": 0.95,
      },
    });
    startRouteFlowAnimation();
  }

  if (!map.getSource("uc01-geofences")) {
    map.addSource("uc01-geofences", {
      type: "geojson",
      data: {
        type: "FeatureCollection",
        features: [
          createCirclePolygon(CHECKPOINTS.puerto_triunfo.coords, CHECKPOINTS.puerto_triunfo.radiusKm),
          createCirclePolygon(CHECKPOINTS.medellin_mayorista.coords, CHECKPOINTS.medellin_mayorista.radiusKm),
        ],
      },
    });
    map.addLayer({
      id: "uc01-geofences-fill",
      type: "fill",
      source: "uc01-geofences",
      paint: { "fill-color": "#00e5a0", "fill-opacity": 0.2 },
    });
    map.addLayer({
      id: "uc01-geofences-stroke",
      type: "line",
      source: "uc01-geofences",
      paint: { "line-color": "#00e5a0", "line-width": 2.2, "line-dasharray": [2, 2] },
    });
  }

  if (!map.getSource("uc01-waypoints")) {
    map.addSource("uc01-waypoints", {
      type: "geojson",
      data: {
        type: "FeatureCollection",
        features: Object.values(CHECKPOINTS).map((cp) => ({
          type: "Feature",
          properties: { label: cp.label },
          geometry: { type: "Point", coordinates: cp.coords },
        })),
      },
    });
    map.addLayer({
      id: "uc01-waypoints-halo",
      type: "circle",
      source: "uc01-waypoints",
      paint: { "circle-radius": 10, "circle-color": "#00ffb2", "circle-opacity": 0.28 },
    });
    map.addLayer({
      id: "uc01-waypoints-dot",
      type: "circle",
      source: "uc01-waypoints",
      paint: {
        "circle-radius": 5,
        "circle-color": "#170b33",
        "circle-stroke-width": 2,
        "circle-stroke-color": "#00ffb2",
      },
    });
  }
}

function initMap() {
  if (!MAPBOX_PUBLIC_TOKEN) return;
  mapboxgl.accessToken = MAPBOX_PUBLIC_TOKEN;
  map = new mapboxgl.Map({
    container: "map",
    style: "mapbox://styles/mapbox/light-v11",
    center: [-74.85, 5.45],
    zoom: 6.5,
    pitch: 20,
    antialias: true,
  });
  map.addControl(new mapboxgl.NavigationControl({ showCompass: false }), "bottom-right");
  map.on("style.load", addRouteAndGeofences);
  map.on("load", () => {
    [CHECKPOINTS.origen, CHECKPOINTS.puerto_triunfo, CHECKPOINTS.medellin_mayorista].forEach((cp) => {
      const el = document.createElement("div");
      el.className = "checkpoint-marker";
      el.textContent = cp.radiusKm > 0 ? `${cp.label} (${cp.radiusKm} km)` : cp.label;
      el.addEventListener("click", (ev) => {
        ev.stopPropagation();
        map.flyTo({ center: cp.coords, zoom: 11, pitch: is3DView ? 48 : 24, speed: 1.2 });
      });
      new mapboxgl.Marker({ element: el, anchor: "bottom", offset: [0, -12] }).setLngLat(cp.coords).addTo(map);
    });
    const req = getActiveRequest();
    if (req) syncMapWithRequest(req, false);
  });
  map.on("click", async (e) => {
    currentGpsCoords = [Number(e.lngLat.lng.toFixed(4)), Number(e.lngLat.lat.toFixed(4))];
    const activeReq = getActiveRequest();
    const target = activeReq ? activeReq.target_checkpoint : "puerto_triunfo";
    await submitConductorRequest(
      `Ping GPS en coordenadas ${currentGpsCoords[0]}, ${currentGpsCoords[1]} solicitando 350.000 para ${
        target === "medellin_mayorista" ? "Medellín" : "Puerto Triunfo"
      }.`
    );
  });
}

function openAuthModal(tab = "login") {
  document.getElementById("auth-modal").hidden = false;
  const isReg = tab === "register";
  document.getElementById("auth-tab-login").classList.toggle("active", !isReg);
  document.getElementById("auth-tab-register").classList.toggle("active", isReg);
  document.getElementById("auth-pane-login").hidden = isReg;
  document.getElementById("auth-pane-register").hidden = !isReg;
  document.getElementById("auth-feedback").hidden = true;
}

function closeAuthModal() {
  document.getElementById("auth-modal").hidden = true;
}

document.addEventListener("DOMContentLoaded", async () => {
  await refreshState();
  initMap();

  document.getElementById("role-btn-conductor").addEventListener("click", () => switchView("conductor"));
  document.getElementById("role-btn-admin").addEventListener("click", () => switchView("admin"));
  document.getElementById("btn-jump-admin").addEventListener("click", () => switchView("admin"));

  document.querySelectorAll(".gps-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.querySelectorAll(".gps-chip").forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
      currentGpsCoords = chip.dataset.coords.split(",").map(Number);
      currentCheckpointHint = chip.dataset.checkpoint;
      renderConductorView();
    });
  });

  document.querySelectorAll(".prompt-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.querySelectorAll(".prompt-chip").forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
      document.getElementById("conductor-input").value = chip.dataset.msg;
      if (chip.dataset.amount) {
        document.getElementById("phone-preview-amount").textContent = chip.dataset.amount;
      }
      currentGpsCoords = chip.dataset.coords.split(",").map(Number);
      currentCheckpointHint = chip.dataset.checkpoint;
      document.querySelectorAll(".gps-chip").forEach((c) => {
        c.classList.toggle("active", c.dataset.coords === chip.dataset.coords);
      });
      renderConductorView();
    });
  });

  document.getElementById("conductor-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const txt = document.getElementById("conductor-input").value.trim();
    if (!txt) return;
    submitConductorRequest(txt);
  });

  document.getElementById("btn-voice-sol").addEventListener("click", toggleVoiceRecording);
  document.getElementById("btn-play-driver-sol").addEventListener("click", () => {
    const req = getActiveRequest();
    if (req) speakWithSol(req.explanation_es);
  });
  document.getElementById("btn-play-admin-sol").addEventListener("click", () => {
    const req = getActiveRequest();
    if (req) speakWithSol(req.explanation_es);
  });

  document.getElementById("btn-approve").addEventListener("click", () => decideActiveRequest(true));
  document.getElementById("btn-reject").addEventListener("click", () => decideActiveRequest(false));
  document.getElementById("btn-reset-demo").addEventListener("click", async () => {
    appState = await apiJson("/api/reset-demo", "POST", {});
    selectedRequestId = null;
    document.getElementById("status-banner").hidden = true;
    renderConductorView();
    renderAdminView();
  });

  // Tabs del .code-card oscuro
  document.getElementById("code-tab-yaml").addEventListener("click", () => {
    document.getElementById("code-tab-yaml").classList.add("on");
    document.getElementById("code-tab-drivers").classList.remove("on");
    document.getElementById("policy-code").hidden = false;
    document.getElementById("drivers-code").hidden = true;
  });
  document.getElementById("code-tab-drivers").addEventListener("click", () => {
    document.getElementById("code-tab-drivers").classList.add("on");
    document.getElementById("code-tab-yaml").classList.remove("on");
    document.getElementById("drivers-code").hidden = false;
    document.getElementById("policy-code").hidden = true;
  });

  document.getElementById("btn-theme").addEventListener("click", () => {
    currentTheme = currentTheme === "light" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", currentTheme);
    document.getElementById("btn-theme").textContent =
      currentTheme === "light" ? "Modo oscuro" : "Modo claro";
    if (map) {
      map.setStyle(
        currentTheme === "dark" ? "mapbox://styles/mapbox/dark-v11" : "mapbox://styles/mapbox/light-v11"
      );
    }
  });

  // Controles Belo del mapa (Ruta completa, 3D, Camión)
  const btnFit = document.getElementById("btn-map-fit");
  const btn3d = document.getElementById("btn-map-3d");
  const btnTruck = document.getElementById("btn-map-truck");
  if (btnFit) {
    btnFit.addEventListener("click", () => {
      btnFit.classList.add("active");
      if (btnTruck) btnTruck.classList.remove("active");
      fitRouteBounds();
    });
  }
  if (btn3d) {
    btn3d.addEventListener("click", () => {
      is3DView = !is3DView;
      btn3d.classList.toggle("active", is3DView);
      if (map) {
        map.easeTo({ pitch: is3DView ? 48 : 18, bearing: is3DView ? -14 : 0, duration: 600 });
      }
    });
  }
  if (btnTruck) {
    btnTruck.addEventListener("click", () => {
      btnTruck.classList.add("active");
      if (btnFit) btnFit.classList.remove("active");
      const req = getActiveRequest();
      if (req) syncMapWithRequest(req, true);
    });
  }

  // Modal Auth
  document.getElementById("btn-open-auth").addEventListener("click", () => openAuthModal("login"));
  document.getElementById("btn-open-register").addEventListener("click", () => openAuthModal("register"));
  document.getElementById("btn-open-register-2").addEventListener("click", () => openAuthModal("register"));
  document.getElementById("btn-close-auth").addEventListener("click", closeAuthModal);
  document.getElementById("auth-tab-login").addEventListener("click", () => openAuthModal("login"));
  document.getElementById("auth-tab-register").addEventListener("click", () => openAuthModal("register"));

  document.getElementById("btn-quick-driver").addEventListener("click", async () => {
    const res = await apiJson("/api/auth/login", "POST", { role: "conductor", identifier: "@conductor_demo_01" });
    currentDriver = res.user;
    document.getElementById("user-pill-label").textContent = currentDriver.belotag;
    switchView("conductor");
    closeAuthModal();
    renderConductorView();
  });

  document.getElementById("btn-quick-admin").addEventListener("click", async () => {
    await apiJson("/api/auth/login", "POST", { role: "admin", identifier: "Dueño de Flota" });
    document.getElementById("user-pill-label").textContent = "Consola Empresa";
    switchView("admin");
    closeAuthModal();
  });

  document.getElementById("login-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fb = document.getElementById("auth-feedback");
    const fbTxt = document.getElementById("auth-feedback-text");
    try {
      const ident = document.getElementById("login-identifier").value.trim();
      const res = await apiJson("/api/auth/login", "POST", { role: "conductor", identifier: ident });
      currentDriver = res.user;
      document.getElementById("user-pill-label").textContent = currentDriver.belotag;
      switchView("conductor");
      closeAuthModal();
      renderConductorView();
    } catch (err) {
      fbTxt.textContent = err.message;
      fb.hidden = false;
    }
  });

  document.getElementById("register-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fb = document.getElementById("auth-feedback");
    const fbTxt = document.getElementById("auth-feedback-text");
    try {
      const res = await apiJson("/api/drivers/register", "POST", {
        name: document.getElementById("reg-name").value,
        email: document.getElementById("reg-email").value,
        belotag: document.getElementById("reg-belotag").value,
        role: "conductor",
      });
      currentDriver = res.driver;
      document.getElementById("user-pill-label").textContent = currentDriver.belotag;
      await refreshState();
      fbTxt.textContent = `Verificado con código ${res.verification_code}. Sesión activa como ${currentDriver.belotag}.`;
      fb.hidden = false;
      setTimeout(() => {
        switchView("conductor");
        closeAuthModal();
      }, 900);
    } catch (err) {
      fbTxt.textContent = err.message;
      fb.hidden = false;
    }
  });

  setInterval(refreshState, 3500);
});
