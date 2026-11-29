// UC-01 · Flota & Anticipos — UI dual Conductor/Administrador con Belo Design System, Mapbox, DeepSeek y Sol Promitierra

const MAPBOX_PUBLIC_TOKEN =
  (window.__APP_CONFIG__ && window.__APP_CONFIG__.MAPBOX_PUBLIC_TOKEN) || "";

const CHECKPOINTS = {
  origen: { label: "Bogotá · Puente Aranda (Salida)", coords: [-74.1155, 4.6285], radiusKm: 0 },
  puerto_triunfo: { label: "Puerto Triunfo · Parada Logística", coords: [-74.7375, 5.9011], radiusKm: 8.0 },
  medellin_mayorista: { label: "Medellín · Central Mayorista Itagüí", coords: [-75.5906, 6.1856], radiusKm: 10.0 },
};

let appState = null;
let selectedRequestId = null;
let activeView = "conductor"; // "conductor" | "admin"
let activeAdminTab = "operar"; // "operar" | "actividad" | "politica"
let currentTheme = "light";
let currentDriver = { name: "Carlos R.", belotag: "@conductor_demo_01", email: "carlos@flota.co" };
let currentGpsCoords = [-74.742, 5.899];
let currentCheckpointHint = "puerto_triunfo";
let map = null;
let driverMarker = null;
let currentAudio = null;

// Voz en vivo (Sol WebSocket o fallback Web Speech API)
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

// Reproducción de voz con Sol Promitierra (+ fallback Web SpeechSynthesis)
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
  label.textContent = recording ? "Detener y enviar" : "Hablar con belo";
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
  setVoiceUi(false, "Transcripción lista · puedes editar o enviar");
}

function startBrowserSpeechFallback() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {
    setVoiceUi(false, "Tu navegador no soporta micrófono directo; escribe tu pedido abajo.");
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
  setVoiceUi(true, "Escuchando en español (micrófono navegador)...");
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
  if (driverObj) {
    currentDriver = driverObj;
  }

  document.getElementById("drv-name").textContent = currentDriver.name;
  document.getElementById("drv-tag").textContent = currentDriver.belotag;
  document.getElementById("drv-trip").textContent = currentDriver.trip_id || "VIAJE-BOG-MED-042";
  document.getElementById("drv-balance").textContent = formatColt(currentDriver.balance_colt || 0);
  document.getElementById("drv-gps-readout").textContent = `${currentGpsCoords[0].toFixed(
    4
  )}, ${currentGpsCoords[1].toFixed(4)}`;

  const latestMine =
    appState.pending_requests.find((r) => r.driver_belotag === currentDriver.belotag) ||
    appState.pending_requests[0];

  const headerEl = document.getElementById("drv-req-header");
  const explEl = document.getElementById("drv-req-explanation");
  const metaEl = document.getElementById("drv-req-meta");
  if (!latestMine) return;

  const badgeMap = {
    pending_approval: ["PENDIENTE ADMIN", "tag-warn"],
    confirmed: ["APROBADO", "tag-ok"],
    rejected: ["RECHAZADO", "tag-block"],
    blocked_geofence: ["BLOQUEADO GPS", "tag-block"],
    blocked_cap: ["TOPE EXCEDIDO", "tag-block"],
  };
  const [badgeText, badgeCls] = badgeMap[latestMine.status] || [latestMine.status, "tag-warn"];
  headerEl.innerHTML = `<strong>${formatColt(latestMine.amount_colt)} · ${
    latestMine.checkpoint_label
  }</strong><span class="tag ${badgeCls}">${badgeText}</span>`;
  explEl.textContent = latestMine.explanation_es;
  metaEl.textContent = `Motor: ${latestMine.intent_source} · ${
    latestMine.tx_id ? "tx_id: " + latestMine.tx_id : "id: " + latestMine.request_id
  }`;
}

function renderAdminView() {
  if (!appState) return;
  document.getElementById("admin-fleet-balance").textContent = formatColt(
    appState.fleet_balance_colt
  );
  document.getElementById("policy-code").textContent = appState.policy_yaml;
  document.getElementById("policy-llm-badge").textContent = appState.capabilities.llm_enabled
    ? "DeepSeek + Core"
    : "Parser + Core";

  const pendingCount = appState.pending_requests.filter(
    (r) => r.status === "pending_approval"
  ).length;
  const badge = document.getElementById("pending-count-badge");
  badge.hidden = pendingCount === 0;
  badge.textContent = String(pendingCount);

  // Pills de selección de solicitudes
  const pillsEl = document.getElementById("request-pills");
  pillsEl.innerHTML = "";
  const activeReq = getActiveRequest();
  appState.pending_requests.slice(0, 4).forEach((req) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = `req-pill ${activeReq && activeReq.request_id === req.request_id ? "active" : ""}`;
    b.textContent = `${formatColt(req.amount_colt)} · ${req.status === "confirmed" ? "OK" : req.status === "pending_approval" ? "HITL" : "BLOQ"}`;
    b.addEventListener("click", () => {
      selectedRequestId = req.request_id;
      renderAdminView();
      syncMapWithRequest(req, true);
    });
    pillsEl.appendChild(b);
  });

  if (activeReq) {
    const isOk = activeReq.status === "pending_approval" || activeReq.status === "confirmed";
    const card = document.getElementById("explain-card");
    card.className = `explain-card ${isOk ? "state-ok" : "state-blocked"}`;
    document.getElementById("explain-actor").textContent = `${activeReq.driver_name} (${activeReq.driver_belotag})`;

    const badgeEl = document.getElementById("explain-badge");
    if (activeReq.status === "confirmed") {
      badgeEl.className = "tag tag-ok";
      badgeEl.textContent = "CONFIRMADO";
    } else if (activeReq.status === "pending_approval") {
      badgeEl.className = "tag tag-ok";
      badgeEl.textContent = "GEOCERCA OK";
    } else if (activeReq.status === "rejected") {
      badgeEl.className = "tag tag-block";
      badgeEl.textContent = "RECHAZADO";
    } else {
      badgeEl.className = "tag tag-block";
      badgeEl.textContent = "BLOQUEO PREVENTIVO";
    }

    document.getElementById("explain-summary").textContent = activeReq.explanation_es;
    document.getElementById("kv-amount").textContent = formatColt(activeReq.amount_colt);
    document.getElementById("kv-recipient").textContent = `${activeReq.driver_belotag} · Fee 0`;
    document.getElementById("kv-distance").textContent = `${activeReq.distance_km} km / máx ${activeReq.radius_km} km`;
    document.getElementById("kv-rule").textContent = `${activeReq.rule_applied} (${activeReq.intent_source})`;

    const bdEl = document.getElementById("uc01b-breakdown");
    if (activeReq.breakdown) {
      const b = activeReq.breakdown;
      bdEl.hidden = false;
      bdEl.innerHTML = `
        <div class="section-label">Desglose UC-01b (Decimal)</div>
        <div class="breakdown-row"><span>Anticipo inicial</span><span>${formatColt(b.anticipo_inicial)}</span></div>
        <div class="breakdown-row"><span>Hospedaje + Transp + Alim</span><span>${formatColt(Number(b.hospedaje) + Number(b.transporte) + Number(b.alimentacion))}</span></div>
        <div class="breakdown-row"><span>No deducible (exceso)</span><span>${formatColt(b.exceso_no_deducible)}</span></div>
        <div class="breakdown-row"><strong>Giro final liquidado</strong><strong>${formatColt(b.giro_final)}</strong></div>
      `;
    } else {
      bdEl.hidden = true;
    }

    const approveBtn = document.getElementById("btn-approve");
    const rejectBtn = document.getElementById("btn-reject");
    approveBtn.disabled = activeReq.status !== "pending_approval" && activeReq.status !== "confirmed";
    approveBtn.textContent =
      activeReq.status === "confirmed"
        ? "Re-probar idempotencia >"
        : activeReq.status === "pending_approval"
        ? "Aprobar giro >"
        : "Bloqueado por regla";
    rejectBtn.disabled = activeReq.status !== "pending_approval";

    document.getElementById("hud-driver-name").textContent = activeReq.driver_name;
    syncMapWithRequest(activeReq, false);
  }

  // Actividad
  const auditEl = document.getElementById("audit-list");
  auditEl.innerHTML = appState.audit_log
    .slice()
    .reverse()
    .map(
      (entry) => `
      <div class="audit-row">
        <div class="audit-top">
          <strong>${entry.action}</strong>
          <span class="tag tag-${entry.tag_type}">${entry.status}</span>
        </div>
        <div>${entry.detail}</div>
        <div class="mono-subtle">${entry.time} · tx:${entry.tx_id} · ${entry.actor}</div>
      </div>`
    )
    .join("");

  // Whitelist conductores
  const wlEl = document.getElementById("whitelist-rows");
  wlEl.innerHTML = appState.drivers
    .map(
      (d) => `
      <div class="driver-row">
        <div>
          <strong>${d.name}</strong>
          <div class="mono-subtle">${d.belotag} · ${d.email}</div>
        </div>
        <span class="tag tag-ok">${formatColt(d.balance_colt)}</span>
      </div>`
    )
    .join("");
}

function syncMapWithRequest(req, fly) {
  if (!map || !req) return;
  const coords = req.gps_coords;
  const isOk = req.status === "pending_approval" || req.status === "confirmed";
  if (!driverMarker) {
    const el = document.createElement("div");
    el.className = `driver-marker ${isOk ? "status-ok" : "status-blocked"}`;
    driverMarker = new mapboxgl.Marker({ element: el }).setLngLat(coords).addTo(map);
  } else {
    driverMarker.getElement().className = `driver-marker ${isOk ? "status-ok" : "status-blocked"}`;
    driverMarker.setLngLat(coords);
  }
  if (fly) {
    map.flyTo({ center: coords, zoom: isOk ? 11.0 : 9.0, speed: 1.2 });
  }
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

function switchAdminTab(tab) {
  activeAdminTab = tab;
  document.querySelectorAll("#view-admin .seg-tab").forEach((b) => {
    b.classList.toggle("active", b.dataset.tab === tab);
  });
  ["operar", "actividad", "politica"].forEach((name) => {
    document.getElementById(`tab-${name}`).hidden = name !== tab;
  });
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
  btn.textContent = "Evaluando con DeepSeek + Core...";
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
    btn.textContent = "Enviar al agente determinístico >";
  }
}

async function decideActiveRequest(approved) {
  const req = getActiveRequest();
  if (!req) return;
  const banner = document.getElementById("status-banner");
  try {
    const res = await apiJson("/api/admin/decide", "POST", {
      request_id: req.request_id,
      approved,
      admin_name: "Dueño de Flota",
    });
    appState = res.state;
    selectedRequestId = res.request.request_id;
    banner.textContent = res.message;
    banner.classList.add("visible");
    speakWithSol(res.speech_text);
    renderConductorView();
    renderAdminView();
  } catch (err) {
    banner.textContent = err.message;
    banner.classList.add("visible");
  }
}

async function addRouteAndGeofences() {
  const resp = await fetch("./data/uc01-route.geojson");
  const routeGeojson = await resp.json();
  if (!map.getSource("uc01-route")) {
    map.addSource("uc01-route", { type: "geojson", data: routeGeojson });
    map.addLayer({
      id: "uc01-route-glow",
      type: "line",
      source: "uc01-route",
      paint: { "line-color": "#5b2fe0", "line-width": 9, "line-opacity": 0.2 },
    });
    map.addLayer({
      id: "uc01-route-line",
      type: "line",
      source: "uc01-route",
      paint: { "line-color": "#5300da", "line-width": 4 },
    });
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
      paint: { "fill-color": "#00e5a0", "fill-opacity": 0.17 },
    });
    map.addLayer({
      id: "uc01-geofences-stroke",
      type: "line",
      source: "uc01-geofences",
      paint: { "line-color": "#00c489", "line-width": 2, "line-dasharray": [2, 2] },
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
    zoom: 6.7,
    pitch: 20,
  });
  map.addControl(new mapboxgl.NavigationControl(), "bottom-right");
  map.on("style.load", addRouteAndGeofences);
  map.on("load", () => {
    [CHECKPOINTS.origen, CHECKPOINTS.puerto_triunfo, CHECKPOINTS.medellin_mayorista].forEach((cp) => {
      const el = document.createElement("div");
      el.className = "checkpoint-marker";
      el.textContent = cp.radiusKm > 0 ? `${cp.label} (${cp.radiusKm} km)` : cp.label;
      new mapboxgl.Marker({ element: el, anchor: "bottom", offset: [0, -10] }).setLngLat(cp.coords).addTo(map);
    });
    const req = getActiveRequest();
    if (req) syncMapWithRequest(req, false);
  });
  map.on("click", async (e) => {
    currentGpsCoords = [Number(e.lngLat.lng.toFixed(4)), Number(e.lngLat.lat.toFixed(4))];
    const activeReq = getActiveRequest();
    const target = activeReq ? activeReq.target_checkpoint : "puerto_triunfo";
    await submitConductorRequest(
      `Verificación GPS manual en coordenadas ${currentGpsCoords[0]}, ${currentGpsCoords[1]} para ${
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
  document.getElementById("auth-feedback").classList.remove("visible");
}

function closeAuthModal() {
  document.getElementById("auth-modal").hidden = true;
}

document.addEventListener("DOMContentLoaded", async () => {
  await refreshState();
  initMap();

  document.getElementById("role-btn-conductor").addEventListener("click", () => switchView("conductor"));
  document.getElementById("role-btn-admin").addEventListener("click", () => switchView("admin"));
  document.querySelectorAll("#view-admin .seg-tab").forEach((b) => {
    b.addEventListener("click", () => switchAdminTab(b.dataset.tab));
  });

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
      document.getElementById("conductor-input").value = chip.dataset.msg;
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
    document.getElementById("status-banner").classList.remove("visible");
    renderConductorView();
    renderAdminView();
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

  // Auth modal bindings
  document.getElementById("btn-open-auth").addEventListener("click", () => openAuthModal("login"));
  document.getElementById("btn-open-register").addEventListener("click", () => openAuthModal("register"));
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
    document.getElementById("user-pill-label").textContent = "Administrador · Flota";
    switchView("admin");
    closeAuthModal();
  });

  document.getElementById("login-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fb = document.getElementById("auth-feedback");
    try {
      const ident = document.getElementById("login-identifier").value.trim();
      const res = await apiJson("/api/auth/login", "POST", { role: "conductor", identifier: ident });
      currentDriver = res.user;
      document.getElementById("user-pill-label").textContent = currentDriver.belotag;
      switchView("conductor");
      closeAuthModal();
      renderConductorView();
    } catch (err) {
      fb.textContent = err.message;
      fb.classList.add("visible");
    }
  });

  document.getElementById("register-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fb = document.getElementById("auth-feedback");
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
      fb.textContent = `Conductor verificado (código ${res.verification_code}). Ya puedes operar como ${currentDriver.belotag}.`;
      fb.classList.add("visible");
      setTimeout(() => {
        switchView("conductor");
        closeAuthModal();
      }, 900);
    } catch (err) {
      fb.textContent = err.message;
      fb.classList.add("visible");
    }
  });

  setInterval(refreshState, 3500);
});
