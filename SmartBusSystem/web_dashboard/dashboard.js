/**
 * Smart Bus System — Dashboard JavaScript
 * ────────────────────────────────────────
 * Polls the Flask backend for attendance and location data.
 * Renders Google Maps markers for each active bus.
 *
 * Config: update BACKEND_URL to match your server IP/port.
 */

const BACKEND_URL  = "http://127.0.0.1:5000";
const REFRESH_MS   = 8000;       // Auto-refresh interval (8 seconds)
const MAPS_CENTER  = { lat: 13.0827, lng: 80.2707 }; // Chennai default
const MAPS_ZOOM    = 12;

// ── State ─────────────────────────────────────────────────────────────────
let previewMap = null;
let mainMap    = null;
let mapMarkers = {};          // bus_id → google.maps.Marker
let refreshTimer = null;

// ── Demo / Fallback data (used when backend is offline) ─────────────────
const DEMO_ATTENDANCE = [
  { id:1, bus_number:"BUS-101", plate_number:"TN01AB1234", driver_name:"Rajesh Kumar", conductor_name:"Anand Vel",   status:"IN",  detected_at:"2024-01-15 07:30:00", confidence_score:0.94 },
  { id:2, bus_number:"BUS-102", plate_number:"TN01CD5678", driver_name:"Suresh Babu",  conductor_name:"Mani Kumar",  status:"IN",  detected_at:"2024-01-15 07:45:00", confidence_score:0.89 },
  { id:3, bus_number:"BUS-101", plate_number:"TN01AB1234", driver_name:"Rajesh Kumar", conductor_name:"Anand Vel",   status:"OUT", detected_at:"2024-01-15 16:10:00", confidence_score:0.92 },
  { id:4, bus_number:"BUS-103", plate_number:"TN01EF9012", driver_name:"Mohan Raj",    conductor_name:"Vijay Anand", status:"IN",  detected_at:"2024-01-15 08:00:00", confidence_score:0.97 },
];

const DEMO_LOCATIONS = [
  { bus_id:1, bus_number:"BUS-101", plate_number:"TN01AB1234", route:"Chennai Central - Tambaram", latitude:13.0827, longitude:80.2707, speed:42.5, logged_at:"2024-01-15 08:32:10" },
  { bus_id:2, bus_number:"BUS-102", plate_number:"TN01CD5678", route:"Koyambedu - Sholinganallur", latitude:13.0700, longitude:80.2350, speed:30.0, logged_at:"2024-01-15 08:31:55" },
  { bus_id:3, bus_number:"BUS-103", plate_number:"TN01EF9012", route:"Anna Nagar - OMR",           latitude:13.0900, longitude:80.2900, speed:55.2, logged_at:"2024-01-15 08:33:01" },
];

const DEMO_BUSES = [
  { bus_number:"BUS-101", plate_number:"TN01AB1234", driver_name:"Rajesh Kumar", conductor_name:"Anand Vel",   route:"Chennai Central - Tambaram", status:"active" },
  { bus_number:"BUS-102", plate_number:"TN01CD5678", driver_name:"Suresh Babu",  conductor_name:"Mani Kumar",  route:"Koyambedu - Sholinganallur", status:"active" },
  { bus_number:"BUS-103", plate_number:"TN01EF9012", driver_name:"Mohan Raj",    conductor_name:"Vijay Anand", route:"Anna Nagar - OMR",           status:"active" },
];

// ── Initialise ─────────────────────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  setDateDefaults();
  refreshAll();
  scheduleRefresh();
});

function setDateDefaults() {
  const today = new Date().toISOString().split("T")[0];
  document.getElementById("attendance-date").value = today;
  document.getElementById("current-date").textContent =
    new Date().toLocaleDateString("en-IN", { weekday:"short", year:"numeric", month:"short", day:"numeric" });
}

function scheduleRefresh() {
  clearInterval(refreshTimer);
  refreshTimer = setInterval(refreshAll, REFRESH_MS);
}

function refreshAll() {
  loadAttendance();
  loadLocations();
  loadBuses();
  document.getElementById("last-updated-text").textContent =
    "Last updated: " + new Date().toLocaleTimeString();
}

// ── Tab navigation ─────────────────────────────────────────────────────────
function showTab(tabName) {
  document.querySelectorAll(".tab-content").forEach(el => el.classList.remove("active"));
  document.querySelectorAll(".nav-item").forEach(el => el.classList.remove("active"));

  document.getElementById(`tab-${tabName}`).classList.add("active");
  document.getElementById(`nav-${tabName}`).classList.add("active");

  const titles = { dashboard:"Dashboard Overview", attendance:"Attendance Records",
                   tracking:"Live Bus Tracking", buses:"Bus Fleet" };
  document.getElementById("page-title").textContent = titles[tabName] || "";

  // Trigger map resize after tab switch (Google Maps needs this)
  if (tabName === "tracking" && mainMap) {
    setTimeout(() => google.maps.event.trigger(mainMap, "resize"), 200);
  }
}

// ── Fetch helpers ──────────────────────────────────────────────────────────
async function apiFetch(endpoint) {
  try {
    const res = await fetch(`${BACKEND_URL}${endpoint}`, { signal: AbortSignal.timeout(5000) });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  } catch {
    return null; // Fall back to demo data
  }
}

// ── ATTENDANCE ─────────────────────────────────────────────────────────────
async function loadAttendance(dateStr = null) {
  const date = dateStr || document.getElementById("attendance-date").value;
  const data = await apiFetch(`/attendance?date=${date}`);
  const records = data?.records ?? DEMO_ATTENDANCE;

  renderAttendanceTable(records);
  renderRecentAttendance(records.slice(0, 5));
  updateKPIs(records);
  updateConnectionStatus(!!data);
}

function renderAttendanceTable(records) {
  const tbody = document.getElementById("attendance-tbody");
  if (!records.length) {
    tbody.innerHTML = `<tr><td colspan="8" class="empty-msg">No records found for this date.</td></tr>`;
    return;
  }
  tbody.innerHTML = records.map((r, i) => `
    <tr>
      <td>${i + 1}</td>
      <td><strong>${r.bus_number}</strong></td>
      <td><code>${r.plate_number}</code></td>
      <td>${r.driver_name || "–"}</td>
      <td>${r.conductor_name || "–"}</td>
      <td><span class="chip ${r.status === "IN" ? "chip-in" : "chip-out"}">${r.status}</span></td>
      <td>${r.detected_at ? r.detected_at.slice(11,19) : "–"}</td>
      <td>${r.confidence_score ? (r.confidence_score * 100).toFixed(0) + "%" : "–"}</td>
    </tr>
  `).join("");
}

function renderRecentAttendance(records) {
  const container = document.getElementById("recent-attendance");
  if (!records.length) {
    container.innerHTML = `<p class="empty-msg">No recent activity.</p>`;
    return;
  }
  container.innerHTML = records.map(r => `
    <div class="att-item">
      <div class="att-badge ${r.status === "IN" ? "badge-in" : "badge-out"}">
        ${r.status === "IN" ? "🟢" : "🟠"}
      </div>
      <div class="att-info">
        <div class="att-bus">${r.bus_number} — ${r.plate_number}</div>
        <div class="att-meta">${r.driver_name || "Unknown Driver"} · ${r.detected_at ? r.detected_at.slice(11,16) : ""}</div>
      </div>
      <span class="att-status ${r.status === "IN" ? "status-in" : "status-out"}">${r.status}</span>
    </div>
  `).join("");
}

function updateKPIs(records) {
  const inCount  = records.filter(r => r.status === "IN").length;
  const outCount = records.filter(r => r.status === "OUT").length;
  const busCount = new Set(records.map(r => r.bus_number)).size;

  animateCounter("kpi-buses-count",  DEMO_BUSES.length);
  animateCounter("kpi-in-count",     inCount);
  animateCounter("kpi-out-count",    outCount);
  animateCounter("kpi-active-count", Object.keys(mapMarkers).length || DEMO_LOCATIONS.length);
}

function animateCounter(id, target) {
  const el = document.getElementById(id);
  const start = parseInt(el.textContent) || 0;
  const step  = (target - start) / 15;
  let current = start;
  const timer = setInterval(() => {
    current += step;
    el.textContent = Math.round(current);
    if (Math.abs(current - target) < 0.5) { el.textContent = target; clearInterval(timer); }
  }, 30);
}

// ── LOCATIONS / MAP ────────────────────────────────────────────────────────
async function loadLocations() {
  const data = await apiFetch("/location");
  const locations = data?.locations ?? DEMO_LOCATIONS;
  updateMapMarkers(locations);
  renderLiveBusList(locations);
  document.getElementById("kpi-active-count").textContent = locations.length;
}

function updateMapMarkers(locations) {
  if (!previewMap && !mainMap) return;

  locations.forEach(loc => {
    const pos = { lat: parseFloat(loc.latitude), lng: parseFloat(loc.longitude) };
    const bid = `bus_${loc.bus_id}`;
    const label = loc.bus_number;

    const infoContent = `
      <div style="font-family:Inter,sans-serif;min-width:180px;padding:4px">
        <div style="font-weight:700;font-size:14px;margin-bottom:6px">🚌 ${loc.bus_number}</div>
        <div style="font-size:12px;color:#555">${loc.route}</div>
        <div style="font-size:12px;margin-top:4px">🏷 ${loc.plate_number}</div>
        <div style="font-size:12px">⚡ ${parseFloat(loc.speed || 0).toFixed(1)} km/h</div>
        <div style="font-size:11px;color:#888;margin-top:4px">🕐 ${loc.logged_at ? loc.logged_at.slice(11,19) : ""}</div>
      </div>
    `;

    [previewMap, mainMap].forEach(map => {
      if (!map) return;
      if (mapMarkers[bid + (map === mainMap ? "_main" : "_prev")]) {
        mapMarkers[bid + (map === mainMap ? "_main" : "_prev")].setPosition(pos);
      } else {
        const marker = new google.maps.Marker({
          position: pos,
          map: map,
          title: label,
          icon: {
            path: google.maps.SymbolPath.FORWARD_CLOSED_ARROW,
            scale: 6,
            fillColor: "#4f7fff",
            fillOpacity: 1,
            strokeColor: "#fff",
            strokeWeight: 2,
          },
          animation: google.maps.Animation.DROP,
        });
        const info = new google.maps.InfoWindow({ content: infoContent });
        marker.addListener("click", () => info.open(map, marker));
        mapMarkers[bid + (map === mainMap ? "_main" : "_prev")] = marker;
      }
    });
  });
}

function refreshMapMarkers() { loadLocations(); }

function renderLiveBusList(locations) {
  const container = document.getElementById("live-bus-list");
  if (!locations.length) {
    container.innerHTML = `<p class="empty-msg">No buses online.</p>`;
    return;
  }
  container.innerHTML = locations.map(loc => `
    <div class="live-bus-item" onclick="panToMarker(${loc.latitude}, ${loc.longitude})">
      <div class="live-bus-num">🚌 ${loc.bus_number}</div>
      <div class="live-bus-info">${loc.route || "–"}</div>
      <div class="live-bus-info">⚡ ${parseFloat(loc.speed || 0).toFixed(1)} km/h</div>
      <div class="live-bus-time">🕐 ${loc.logged_at ? loc.logged_at.slice(11,16) : "–"}</div>
    </div>
  `).join("");
}

function panToMarker(lat, lng) {
  if (mainMap) mainMap.panTo({ lat: parseFloat(lat), lng: parseFloat(lng) });
  showTab("tracking");
}

// ── BUSES ──────────────────────────────────────────────────────────────────
function loadBuses() {
  const buses = DEMO_BUSES; // Replace with API call when bus list endpoint is added
  const grid = document.getElementById("bus-cards-grid");
  grid.innerHTML = buses.map(b => `
    <div class="bus-card">
      <div class="bus-card-header">
        <div class="bus-card-icon">🚌</div>
        <div>
          <div class="bus-card-number">${b.bus_number}</div>
          <div class="bus-card-route">${b.route}</div>
        </div>
      </div>
      <div class="bus-card-row"><span class="row-key">Plate</span><span class="row-value">${b.plate_number}</span></div>
      <div class="bus-card-row"><span class="row-key">Driver</span><span class="row-value">${b.driver_name}</span></div>
      <div class="bus-card-row"><span class="row-key">Conductor</span><span class="row-value">${b.conductor_name}</span></div>
      <div class="bus-card-row"><span class="row-key">Status</span>
        <span class="chip ${b.status === "active" ? "chip-in" : "chip-out"}">${b.status}</span>
      </div>
    </div>
  `).join("");
}

// ── Google Maps Callback ───────────────────────────────────────────────────
function initMaps() {
  // Small preview map on the dashboard tab
  previewMap = new google.maps.Map(document.getElementById("map-preview"), {
    center: MAPS_CENTER,
    zoom: MAPS_ZOOM,
    disableDefaultUI: true,
    gestureHandling: "none",
    styles: darkMapStyle(),
  });

  // Full-size map on the tracking tab
  mainMap = new google.maps.Map(document.getElementById("main-map"), {
    center: MAPS_CENTER,
    zoom: MAPS_ZOOM,
    styles: darkMapStyle(),
  });

  // Load initial markers after maps are ready
  loadLocations();
}

// ── Connection status badge ────────────────────────────────────────────────
function updateConnectionStatus(online) {
  const el      = document.getElementById("conn-status");
  const dot     = el.querySelector(".status-dot");
  const txt     = el.querySelector("span:last-child");
  dot.className = "status-dot " + (online ? "online" : "offline");
  txt.textContent = online ? "Connected" : "Demo Mode";
}

// ── Google Maps Dark Style ─────────────────────────────────────────────────
function darkMapStyle() {
  return [
    { elementType: "geometry",   stylers: [{ color: "#1d2c4d" }] },
    { elementType: "labels.text.fill", stylers: [{ color: "#8ec3b9" }] },
    { elementType: "labels.text.stroke", stylers: [{ color: "#1a3646" }] },
    { featureType: "road", elementType: "geometry", stylers: [{ color: "#304a7d" }] },
    { featureType: "road", elementType: "labels.text.fill", stylers: [{ color: "#98a5be" }] },
    { featureType: "water", elementType: "geometry", stylers: [{ color: "#0e1626" }] },
    { featureType: "poi",   stylers: [{ visibility: "off" }] },
    { featureType: "transit", stylers: [{ visibility: "off" }] },
  ];
}
