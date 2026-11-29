// UC-01 · Agente de Anticipos con Geocerca (Mapbox + Políticas YAML determinísticas + Identidad Belo)

// Token inyectado en runtime por config.js (env MAPBOX_PUBLIC_TOKEN en Dokploy) o query ?mapbox_token=
const MAPBOX_PUBLIC_TOKEN =
  (window.__APP_CONFIG__ && window.__APP_CONFIG__.MAPBOX_PUBLIC_TOKEN) ||
  new URLSearchParams(window.location.search).get("mapbox_token") ||
  "";

// Emulación conceptual de reglas de contrato inteligente en YAML (sin blockchain on-chain)
const POLICY_YAML = `uc01_geofence_policy:
  mode: "yaml_deterministic_harness" # Descarta smart contract on-chain
  rail: "BELOTAG"                    # Fee 0 COP (verificado en belo_get_transfer_networks)
  currency: "COLt"                   # 1:1 COP, 0 decimales
  require_gps_inside_geofence: true
  idempotency_window_seconds: 60
  checkpoints:
    puerto_triunfo:
      label: "Parada Logística Puerto Triunfo"
      center: [-74.7375, 5.9011]
      radius_km: 8.0
      max_advance_colt: 400000
    medellin_mayorista:
      label: "Central Mayorista Itagüí (Medellín)"
      center: [-75.5906, 6.1856]
      radius_km: 10.0
      max_settlement_colt: 1000000`;

const CHECKPOINTS = {
  origen: {
    id: "origen",
    label: "Bogotá · Puente Aranda (Salida)",
    coords: [-74.1155, 4.6285],
    radiusKm: 0,
  },
  puerto_triunfo: {
    id: "puerto_triunfo",
    label: "Puerto Triunfo · Parada Logística",
    coords: [-74.7375, 5.9011],
    radiusKm: 8.0,
    maxAmount: 400000,
  },
  medellin_mayorista: {
    id: "medellin_mayorista",
    label: "Medellín · Central Mayorista Itagüí",
    coords: [-75.5906, 6.1856],
    radiusKm: 10.0,
    maxAmount: 1000000,
  },
};

const SCENARIOS = [
  {
    id: "sc-1-puerto-triunfo",
    title: "Caso 1 · En geocerca (Puerto Triunfo)",
    badge: "AUTORIZABLE",
    badgeType: "ok",
    description:
      "Transportista reporta llegada a parada intermedia y pide anticipo de combustible/peajes por 350.000 COLt.",
    tripId: "VIAJE-BOG-MED-042",
    driverName: "Carlos R. (Conductor)",
    belotag: "@conductor_demo_01",
    targetCheckpoint: "puerto_triunfo",
    driverCoords: [-74.742, 5.899], // 0.55 km del centro (medido con Mapbox distance_tool)
    amountColt: 350000,
    operationType: "anticipo_ruta",
    extraDetail: "Tope de parada: 400.000 COLt · Red BELOTAG (fee 0 COLt)",
  },
  {
    id: "sc-2-fuera-geocerca",
    title: "Caso 2 · Fuera de geocerca (Marinilla)",
    badge: "BLOQUEADO",
    badgeType: "block",
    description:
      "Pide 650.000 COLt alegando llegada a Medellín, pero su GPS está a 36.64 km del destino.",
    tripId: "VIAJE-BOG-MED-042",
    driverName: "Carlos R. (Conductor)",
    belotag: "@conductor_demo_01",
    targetCheckpoint: "medellin_mayorista",
    driverCoords: [-75.263, 6.136], // 36.635 km del destino (medido con Mapbox distance_tool)
    amountColt: 650000,
    operationType: "anticipo_destino",
    extraDetail: "Discrepancia GPS: fuera de radio autorizado (10 km)",
  },
  {
    id: "sc-3-liquidacion-medellin",
    title: "Caso 3 · Llegada a Medellín + Liquidación UC-01b",
    badge: "HITL · 380K",
    badgeType: "warn",
    description:
      "Llegada verificada en Central Mayorista. Liquidación determinística (anticipo 1M − gastos + comisión = 380.000 COLt).",
    tripId: "VIAJE-BOG-MED-042",
    driverName: "Carlos R. (Conductor)",
    belotag: "@conductor_demo_01",
    targetCheckpoint: "medellin_mayorista",
    driverCoords: [-75.588, 6.187], // 0.32 km dentro de geocerca destino
    amountColt: 380000,
    operationType: "liquidacion_final",
    extraDetail: "Cálculo puro Decimal (UC-01b): giro final 380.000 COLt",
  },
];

// Estado en memoria (idempotencia + auditoría)
const executedKeys = new Map();
const auditLog = [];
let currentScenario = SCENARIOS[0];
let currentTheme = "light";
let map;
let driverMarker;

function formatColt(n) {
  return `${Math.round(n).toLocaleString("es-CO")} COLt`;
}

// Haversine en km (determinístico en el cliente, consistente con Mapbox distance_tool)
function haversineKm([lon1, lat1], [lon2, lat2]) {
  const R = 6371.0088;
  const toRad = (d) => (d * Math.PI) / 180;
  const dLat = toRad(lat2 - lat1);
  const dLon = toRad(lon2 - lon1);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(a));
}

// Genera polígono GeoJSON circular (64 vértices) para visualizar la geocerca exacta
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

function evaluateDeterministicPolicy(scenario) {
  const cp = CHECKPOINTS[scenario.targetCheckpoint];
  const distKm = haversineKm(scenario.driverCoords, cp.coords);
  const inside = distKm <= cp.radiusKm;
  const withinCap = scenario.amountColt <= cp.maxAmount;
  const idempotencyKey = `${scenario.tripId}:${scenario.operationType}:${scenario.targetCheckpoint}:${scenario.amountColt}`;

  let decision = "READY_FOR_HITL";
  let ruleApplied = "geofence_ok_and_within_cap";
  let explanation = "";

  if (!inside) {
    decision = "BLOCKED_GEOFENCE";
    ruleApplied = "require_gps_inside_geofence";
    explanation = `Desembolso detenido por el arnés determinístico: el GPS del transportista está a ${distKm.toFixed(
      2
    )} km de ${cp.label} (radio máximo permitido: ${cp.radiusKm} km). No se movió dinero. Requiere verificación o rechazo humano.`;
  } else if (!withinCap) {
    decision = "BLOCKED_CAP";
    ruleApplied = "max_advance_colt_exceeded";
    explanation = `El transportista está dentro de la geocerca (${distKm.toFixed(
      2
    )} km), pero el monto solicitado (${formatColt(
      scenario.amountColt
    )}) supera el tope de la política YAML (${formatColt(cp.maxAmount)}).`;
  } else {
    explanation = `Ubicación verificada dentro de la geocerca de ${
      cp.label
    } (${distKm.toFixed(2)} km ≤ ${
      cp.radiusKm
    } km). Se preparó giro de ${formatColt(scenario.amountColt)} a ${
      scenario.belotag
    } por red BELOTAG con comisión $0. Pulsa Aprobar para ejecutar.`;
  }

  return { cp, distKm, inside, withinCap, decision, ruleApplied, explanation, idempotencyKey };
}

function renderScenarios() {
  const container = document.getElementById("scenario-list");
  container.innerHTML = "";
  SCENARIOS.forEach((sc) => {
    const btn = document.createElement("button");
    btn.className = `scenario-btn ${sc.id === currentScenario.id ? "active" : ""}`;
    btn.innerHTML = `
      <div class="scenario-head">
        <strong>${sc.title}</strong>
        <span class="tag tag-${sc.badgeType}">${sc.badge}</span>
      </div>
      <div class="scenario-desc">${sc.description}</div>
    `;
    btn.addEventListener("click", () => selectScenario(sc, true));
    container.appendChild(btn);
  });
}

function renderExplainCard(scenario, evaluation) {
  const card = document.getElementById("explain-card");
  const isOk = evaluation.decision === "READY_FOR_HITL";
  card.className = `explain-card ${isOk ? "state-ok" : "state-blocked"}`;

  document.getElementById("explain-badge").className = `tag ${
    isOk ? "tag-ok" : "tag-block"
  }`;
  document.getElementById("explain-badge").textContent = isOk
    ? "GEOCERCA OK"
    : "BLOQUEO PREVENTIVO";

  document.getElementById("explain-summary").textContent = evaluation.explanation;
  document.getElementById("kv-amount").textContent = formatColt(scenario.amountColt);
  document.getElementById("kv-recipient").textContent = `${scenario.belotag} · Fee 0`;
  document.getElementById("kv-distance").textContent = `${evaluation.distKm.toFixed(
    2
  )} km / máx ${evaluation.cp.radiusKm} km`;
  document.getElementById("kv-rule").textContent = evaluation.ruleApplied;

  const approveBtn = document.getElementById("btn-approve");
  approveBtn.disabled = !isOk;
  approveBtn.textContent = isOk ? "Aprobar giro (HITL)" : "Bloqueado por geocerca";

  const banner = document.getElementById("status-banner");
  banner.classList.remove("visible");
  banner.textContent = "";
}

function renderAuditLog() {
  const container = document.getElementById("audit-list");
  if (!auditLog.length) {
    container.innerHTML = `<div class="audit-item"><span class="audit-meta">Aún no hay eventos registrados. Selecciona un escenario y pulsa Aprobar o Rechazar.</span></div>`;
    return;
  }
  container.innerHTML = auditLog
    .slice()
    .reverse()
    .map(
      (entry) => `
      <div class="audit-item">
        <div class="audit-top">
          <strong>${entry.action}</strong>
          <span class="tag tag-${entry.tagType}">${entry.status}</span>
        </div>
        <div>${entry.detail}</div>
        <div class="audit-meta">${entry.time} · tx:${entry.txId} · key:${entry.keyShort}</div>
      </div>`
    )
    .join("");
}

function pushAudit(action, status, tagType, detail, key, txId = "—") {
  const now = new Date().toLocaleTimeString("es-CO", { hour12: false });
  auditLog.push({
    time: now,
    action,
    status,
    tagType,
    detail,
    txId,
    keyShort: key.slice(0, 26),
  });
  renderAuditLog();
}

function updateDriverMarker(coords, isOk) {
  if (!map) return;
  if (!driverMarker) {
    const el = document.createElement("div");
    el.className = `driver-marker ${isOk ? "status-ok" : "status-blocked"}`;
    el.title = "Ubicación GPS del transportista";
    driverMarker = new mapboxgl.Marker({ element: el }).setLngLat(coords).addTo(map);
  } else {
    const el = driverMarker.getElement();
    el.className = `driver-marker ${isOk ? "status-ok" : "status-blocked"}`;
    driverMarker.setLngLat(coords);
  }
}

function selectScenario(scenario, fly = true) {
  currentScenario = { ...scenario };
  const evaluation = evaluateDeterministicPolicy(currentScenario);
  renderScenarios();
  renderExplainCard(currentScenario, evaluation);
  updateDriverMarker(currentScenario.driverCoords, evaluation.inside);

  if (map && fly) {
    map.flyTo({
      center: currentScenario.driverCoords,
      zoom: evaluation.inside ? 11.2 : 9.2,
      speed: 1.25,
      essential: true,
    });
  }
}

function handleApprove() {
  const ev = evaluateDeterministicPolicy(currentScenario);
  const banner = document.getElementById("status-banner");
  if (ev.decision !== "READY_FOR_HITL") {
    return;
  }

  // Protección de idempotencia (evita doble giro si el aprobador pulsa dos veces)
  if (executedKeys.has(ev.idempotencyKey)) {
    const prevTx = executedKeys.get(ev.idempotencyKey);
    banner.textContent = `Idempotencia activa: ya se ejecutó este giro (tx_id: ${prevTx}). No se generó un segundo desembolso.`;
    banner.classList.add("visible");
    pushAudit(
      "Reintento bloqueado (Idempotencia)",
      "DEDUP",
      "warn",
      `Se devolvió el tx original ${prevTx} sin mover fondos nuevamente.`,
      ev.idempotencyKey,
      prevTx
    );
    return;
  }

  const txId = "belo_" + Math.random().toString(36).slice(2, 10);
  executedKeys.set(ev.idempotencyKey, txId);
  banner.textContent = `Giro confirmado en modo mock Belo MCP · ${formatColt(
    currentScenario.amountColt
  )} → ${currentScenario.belotag} · tx_id: ${txId}`;
  banner.classList.add("visible");

  pushAudit(
    `Aprobado · ${formatColt(currentScenario.amountColt)}`,
    "CONFIRMED",
    "ok",
    `GPS verificado (${ev.distKm.toFixed(2)} km en ${ev.cp.label}) · Red BELOTAG fee 0.`,
    ev.idempotencyKey,
    txId
  );
}

function handleReject() {
  const ev = evaluateDeterministicPolicy(currentScenario);
  const banner = document.getElementById("status-banner");
  banner.textContent = `Operación rechazada por el aprobador humano. Cero movimientos de fondos.`;
  banner.classList.add("visible");
  pushAudit(
    `Rechazado · ${formatColt(currentScenario.amountColt)}`,
    "REJECTED",
    "block",
    `Decisión manual en ${ev.cp.label} (distancia GPS: ${ev.distKm.toFixed(2)} km).`,
    ev.idempotencyKey,
    "none"
  );
}

async function addRouteAndGeofences() {
  const resp = await fetch("./data/uc01-route.geojson");
  const routeGeojson = await resp.json();

  if (!map.getSource("uc01-route")) {
    map.addSource("uc01-route", { type: "geojson", data: routeGeojson });
  }
  if (!map.getLayer("uc01-route-glow")) {
    map.addLayer({
      id: "uc01-route-glow",
      type: "line",
      source: "uc01-route",
      layout: { "line-join": "round", "line-cap": "round" },
      paint: {
        "line-color": currentTheme === "dark" ? "#7c5cff" : "#5b2fe0",
        "line-width": 10,
        "line-opacity": 0.22,
      },
    });
  }
  if (!map.getLayer("uc01-route-line")) {
    map.addLayer({
      id: "uc01-route-line",
      type: "line",
      source: "uc01-route",
      layout: { "line-join": "round", "line-cap": "round" },
      paint: {
        "line-color": currentTheme === "dark" ? "#8b6eff" : "#5300da",
        "line-width": 4,
      },
    });
  }

  const geofences = {
    type: "FeatureCollection",
    features: [
      createCirclePolygon(
        CHECKPOINTS.puerto_triunfo.coords,
        CHECKPOINTS.puerto_triunfo.radiusKm
      ),
      createCirclePolygon(
        CHECKPOINTS.medellin_mayorista.coords,
        CHECKPOINTS.medellin_mayorista.radiusKm
      ),
    ],
  };

  if (!map.getSource("uc01-geofences")) {
    map.addSource("uc01-geofences", { type: "geojson", data: geofences });
  }
  if (!map.getLayer("uc01-geofences-fill")) {
    map.addLayer({
      id: "uc01-geofences-fill",
      type: "fill",
      source: "uc01-geofences",
      paint: {
        "fill-color": "#00e5a0",
        "fill-opacity": currentTheme === "dark" ? 0.2 : 0.16,
      },
    });
  }
  if (!map.getLayer("uc01-geofences-stroke")) {
    map.addLayer({
      id: "uc01-geofences-stroke",
      type: "line",
      source: "uc01-geofences",
      paint: {
        "line-color": "#00c489",
        "line-width": 2,
        "line-dasharray": [2, 2],
      },
    });
  }
}

function addCheckpointLabels() {
  [CHECKPOINTS.origen, CHECKPOINTS.puerto_triunfo, CHECKPOINTS.medellin_mayorista].forEach(
    (cp) => {
      const el = document.createElement("div");
      el.className = "checkpoint-marker";
      el.textContent =
        cp.radiusKm > 0 ? `${cp.label} (${cp.radiusKm} km)` : cp.label;
      new mapboxgl.Marker({ element: el, anchor: "bottom", offset: [0, -10] })
        .setLngLat(cp.coords)
        .addTo(map);
    }
  );
}

function initMap() {
  mapboxgl.accessToken = MAPBOX_PUBLIC_TOKEN;
  map = new mapboxgl.Map({
    container: "map",
    style: "mapbox://styles/mapbox/light-v11",
    center: [-74.85, 5.45],
    zoom: 6.7,
    pitch: 22,
  });

  map.addControl(new mapboxgl.NavigationControl(), "bottom-right");

  map.on("style.load", async () => {
    await addRouteAndGeofences();
  });

  map.on("load", () => {
    addCheckpointLabels();
    selectScenario(SCENARIOS[0], false);
  });

  // Permite hacer clic en cualquier punto del mapa para simular un ping GPS en vivo
  map.on("click", (e) => {
    const clickedCoords = [
      Number(e.lngLat.lng.toFixed(4)),
      Number(e.lngLat.lat.toFixed(4)),
    ];
    currentScenario = {
      ...currentScenario,
      driverCoords: clickedCoords,
    };
    const ev = evaluateDeterministicPolicy(currentScenario);
    renderExplainCard(currentScenario, ev);
    updateDriverMarker(clickedCoords, ev.inside);
    pushAudit(
      "Ping GPS simulado en mapa",
      ev.inside ? "IN_ZONE" : "OUT_OF_ZONE",
      ev.inside ? "ok" : "block",
      `[${clickedCoords[0]}, ${clickedCoords[1]}] → ${ev.distKm.toFixed(
        2
      )} km de ${ev.cp.label}.`,
      ev.idempotencyKey
    );
  });
}

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("policy-code").textContent = POLICY_YAML;
  document.getElementById("btn-approve").addEventListener("click", handleApprove);
  document.getElementById("btn-reject").addEventListener("click", handleReject);
  document.getElementById("btn-fit-route").addEventListener("click", () => {
    if (map) {
      map.flyTo({ center: [-74.85, 5.45], zoom: 6.7, pitch: 22 });
    }
  });
  document.getElementById("btn-theme").addEventListener("click", () => {
    currentTheme = currentTheme === "light" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", currentTheme);
    document.getElementById("btn-theme").textContent =
      currentTheme === "light" ? "Modo oscuro" : "Modo claro";
    if (map) {
      map.setStyle(
        currentTheme === "dark"
          ? "mapbox://styles/mapbox/dark-v11"
          : "mapbox://styles/mapbox/light-v11"
      );
    }
  });

  renderScenarios();
  renderAuditLog();
  initMap();
});
