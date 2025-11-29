# Smart AI + IoT Cloud Dashboard — Spec-Accurate Streamlit Build
# - Title + subtitle + LIVE indicator
# - 3-column desktop layout (stacks on mobile)
# - Left: Alerts (scrollable, color-coded, auto-updating)
# - Top-right: RTSP placeholder panel (16:9, dark gradient, waiting dot)
# - Bottom-right: Sensor gauges (Temp/Humidity/Gas) with status colors + hover glow
# - Bottom-right: GPS (ISS API) + dark Folium map + blue glow marker
# - Detection Log (rolling last 10) under video
# - Auto-refresh: 3s (sensors/alerts/detections), 5s (GPS)
# - Footer text per spec
# - Fully responsive + premium steel-blue neon styling

import time
import random
from collections import deque
from datetime import datetime
import requests
import streamlit as st
from streamlit_folium import st_folium
import folium

# ---------------- Page config ----------------
st.set_page_config(layout="wide", page_title="IoT Dashboard")

# ---------------- CSS (final fixed version) ----------------
st.markdown("""
<link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@600;700&family=Exo+2:wght@400;600&display=swap" rel="stylesheet">

<style>
:root {
  --bg:#0a0e27;
  --card:#141b2d;
  --accent:#00d4ff;
  --green:#00ff88;
  --muted:#8b92a8;
  --text:#e0e6ed;
  --danger:#ff4757;
  --warn:#ffa502;
  --border:rgba(0,212,255,0.1);
}

html, body, [data-testid="stAppViewContainer"] {
  background:var(--bg);
  color:var(--text);
  font-family:'Exo 2',sans-serif;
}
h1,h2,h3,.title {
  font-family:'Orbitron',sans-serif;
  letter-spacing:.5px;
}

/* HEADER */
.header-wrap {
  display:flex;
  align-items:center;
  justify-content:space-between;
  gap:12px;
  margin-bottom:12px;
}
.title-grad {
  font-size:28px;
  font-weight:700;
  background:linear-gradient(90deg,#00d4ff,#00ff88);
  -webkit-background-clip:text;
  background-clip:text;
  color:transparent;
}
.subtitle {
  color:var(--muted);
  margin-top:-6px;
}
.badge {
  display:inline-flex;
  align-items:center;
  gap:8px;
  padding:6px 12px;
  border-radius:999px;
  border:1px solid var(--border);
  background:rgba(0,212,255,0.06);
  color:var(--green);
}
.dot {
  width:10px;
  height:10px;
  border-radius:50%;
  display:inline-block;
  background:var(--green);
  box-shadow:0 0 12px var(--green);
}
@keyframes pulse {
  0%{transform:scale(.92);opacity:.7;}
  50%{transform:scale(1.15);opacity:1;}
  100%{transform:scale(.92);opacity:.7;}
}
.badge .dot {
  animation:pulse 1.6s infinite;
}

/* CARD BASE */
.card {
  background:var(--card);
  border:1px solid var(--border);
  border-radius:16px;
  padding:16px;
  box-shadow:0 0 18px rgba(0,0,0,.25);
  transition: box-shadow .2s ease, transform .2s ease;
}
.card:hover {
  box-shadow:0 0 22px rgba(0,212,255,.15);
  transform: translateY(-1px);
}

/* ALERTS */
.scroll-y {
  max-height:420px;
  overflow-y:auto;
  padding-right:6px;
}
.alert-item {
  background:rgba(255,255,255,0.02);
  border-left:6px solid var(--accent);
  padding:10px 12px;
  border-radius:12px;
  margin-bottom:10px;
  border:1px solid var(--border);
}
.alert-time {
  color:var(--muted);
  font-size:12px;
  margin-top:4px;
}

/* VIDEO PANEL */
.rtsp-box {
  position:relative;
  width:100%;
  aspect-ratio:16/9;
  border-radius:16px;
  overflow:hidden;
  background:linear-gradient(135deg,#1a1f3a,#0a0e27);
  border:1px solid var(--border);
  box-shadow:0 0 28px rgba(0,212,255,.18);
  display:flex;
  align-items:center;
  justify-content:center;
  flex-direction:column;
  gap:8px;
}
.rtsp-icon {
  font-size:28px;
  opacity:.9;
}
.wait {
  display:flex;
  align-items:center;
  gap:8px;
  color:#ff6b6b;
}
.wait .dot {
  background:#ff4757;
  box-shadow:0 0 14px #ff4757;
}

/* SENSOR GRID */
.sensor-grid {
  display:grid;
  grid-template-columns: repeat(3, minmax(200px,1fr));
  gap:14px;
  width:100%;
}
.sensor-card {
  background:var(--card);
  border:1px solid var(--border);
  border-radius:16px;
  padding:14px;
  display:flex;
  align-items:center;
  justify-content:center;
  flex-direction:column;
  gap:10px;
  transition: box-shadow .2s ease, transform .2s ease;
}
.sensor-card:hover {
  box-shadow:0 0 24px rgba(0,212,255,.35);
  transform: translateY(-2px) scale(1.02);
}
.gauge {
  position:relative;
  width:170px;
  height:170px;
  border-radius:50%;
  background: radial-gradient(circle at 35% 35%, #0f152a, #0b1022);
  box-shadow: inset 0 0 16px rgba(0,0,0,.6);
}
.gauge-ring {
  position:absolute;
  inset:10px;
  border-radius:50%;
  background:
    radial-gradient(circle at 50% 50%, rgba(0,0,0,0) 62%, rgba(0,0,0,.55) 64%, rgba(0,0,0,0) 66%),
    conic-gradient(var(--ring-color) calc(var(--val)*1%), rgba(255,255,255,0.08) 0);
  mask: radial-gradient(circle at 50% 50%, rgba(0,0,0,1) 62%, rgba(0,0,0,0) 63%);
  box-shadow: 0 0 24px rgba(0,212,255,.12) inset;
}
.gauge-value {
  position:relative;
  z-index:2;
  font-family:'Orbitron',sans-serif;
  font-size:28px;
  color:var(--accent);
}
.gauge-label {
  color:var(--muted);
  font-weight:600;
}
.status-chip {
  font-size:12px;
  padding:2px 10px;
  border-radius:999px;
  border:1px solid var(--border);
  background:rgba(255,255,255,.03);
}
.footer {
  margin-top:10px;
  color:var(--muted);
  text-align:center;
  font-size:12px;
}
@media (max-width: 992px) {
  .sensor-grid{ grid-template-columns: 1fr; }
}
</style>
""", unsafe_allow_html=True)


# ---------------- Header ----------------
st.markdown("""
<div class="header-wrap">
  <div>
    <div class="title-grad">Smart AI + IoT Cloud Dashboard</div>
    <div class="subtitle">Real-time monitoring and analytics</div>
  </div>
  <div class="badge"><span class="dot"></span> Live</div>
</div>
""", unsafe_allow_html=True)

# ---------------- Session State ----------------
if "alerts" not in st.session_state: st.session_state.alerts = deque(maxlen=100)
if "det_log" not in st.session_state: st.session_state.det_log = deque(maxlen=10)
if "last_gps" not in st.session_state: st.session_state.last_gps = 0.0
if "gps" not in st.session_state: st.session_state.gps = {"lat": 0.0, "lon": 0.0}
if "last_sensor" not in st.session_state: st.session_state.last_sensor = 0.0
if "temp" not in st.session_state: st.session_state.temp = random.uniform(20, 40)
if "hum"  not in st.session_state: st.session_state.hum  = random.uniform(40, 90)
if "gas"  not in st.session_state: st.session_state.gas  = random.uniform(100, 500)
if "prev_temp" not in st.session_state: st.session_state.prev_temp = st.session_state.temp
if "prev_hum"  not in st.session_state: st.session_state.prev_hum  = st.session_state.hum
if "prev_gas"  not in st.session_state: st.session_state.prev_gas  = st.session_state.gas
if "last_update_ts" not in st.session_state: st.session_state.last_update_ts = ""

# ---------------- Helpers ----------------
def fetch_gps():
    try:
        with st.spinner("Fetching GPS…"):
            r = requests.get("https://api.wheretheiss.at/v1/satellites/25544", timeout=5)
        if r.status_code == 200:
            d = r.json()
            return float(d.get("latitude", 0.0)), float(d.get("longitude", 0.0))
    except Exception:
        pass
    return st.session_state.gps["lat"], st.session_state.gps["lon"]

def add_random_alert():
    items = [
        ("⚠", "Gas leak detected", "danger"),
        ("🌡", "High temperature alert", "warn"),
        ("✓",  "Systems stable", "success"),
        ("👁", "Motion detected", "success"),
    ]
    icon, msg, sev = random.choice(items)
    color = {"danger":"#ff4757", "warn":"#ffa502", "success":"#00ff88"}[sev]
    ts = datetime.now().strftime("%H:%M:%S")
    st.session_state.alerts.append((icon, msg, ts, color))

def simulate_detection_log():
    # Simulated detections for dashboard-only mode
    items = ["person", "car", "bicycle", "dog", "cat", "motorcycle"]
    label = random.choice(items)
    conf = round(random.uniform(80, 99.5), 1)
    ts = datetime.now().strftime("%H:%M:%S")
    st.session_state.det_log.append((ts, label, conf))

# ---------------- Timed updates ----------------
now = time.time()
# sensors & alerts & detections every 3s
if now - st.session_state.last_sensor >= 3.0:
    st.session_state.prev_temp = st.session_state.temp
    st.session_state.prev_hum  = st.session_state.hum
    st.session_state.prev_gas  = st.session_state.gas
    st.session_state.temp = max(20, min(40, st.session_state.temp + random.uniform(-0.8, 0.8)))
    st.session_state.hum  = max(40, min(90, st.session_state.hum  + random.uniform(-3.0, 3.0)))
    st.session_state.gas  = max(100, min(500, st.session_state.gas + random.uniform(-20, 20)))
    st.session_state.last_update_ts = datetime.now().strftime("%H:%M:%S")

    add_random_alert()
    simulate_detection_log()

    st.session_state.last_sensor = now

# GPS every 5s
if now - st.session_state.last_gps >= 5.0:
    lat, lon = fetch_gps()
    st.session_state.gps = {"lat": lat, "lon": lon}
    st.session_state.last_gps = now

# ---------------- Layout: 3-column grid ----------------
col1, col2, col3 = st.columns([1.0, 1.65, 1.25], gap="large")

# 1) Left: Alerts & Detection Panel
with col1:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("### Alert & Detection Panel")
    st.markdown(f'<div class="badge" style="color:#00d4ff;">Active Alerts: {len(st.session_state.alerts)}</div>', unsafe_allow_html=True)
    st.write("")
    st.markdown('<div class="scroll-y">', unsafe_allow_html=True)
    for icon, msg, ts, color in list(st.session_state.alerts)[-10:][::-1]:
        st.markdown(
            f"""<div class="alert-item" style="border-left-color:{color};">
                   <div><b>{icon} {msg}</b></div>
                   <div class="alert-time">{ts}</div>
                </div>""",
            unsafe_allow_html=True,
        )
    st.markdown('</div></div>', unsafe_allow_html=True)

# 2) Top-Right: Live Video Stream (placeholder)
with col2:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("### Live Video Stream")
    st.markdown("""
      <div class="rtsp-box">
        <div class="rtsp-icon">📹</div>
        <div style="opacity:.95;">RTSP Stream Placeholder</div>
        <div class="wait"><span class="dot"></span> <span>Waiting for stream...</span></div>
        <div style="color:var(--muted); font-size:12px;">Connect to: <code>rtsp://your-stream-url</code></div>
      </div>
    """, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    # Detection Log (rolling 10)
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("### 📜 Object Detection Log (last 10)")
    for ts, obj, conf in list(st.session_state.det_log)[::-1]:
        st.markdown(
            f"""<div class="alert-item" style="border-left-color:#00d4ff;">
                   <div><b>{obj}</b> — {conf}%</div>
                   <div class="alert-time">{ts}</div>
                </div>""",
            unsafe_allow_html=True,
        )
    st.markdown('</div>', unsafe_allow_html=True)

# 3) Bottom-Right: Sensors (row of 3) + GPS
with col3:
    # --- Sensor Panel ---
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("### Sensor Status")
    st.caption(f"Last update: {st.session_state.last_update_ts}")

    # Current values + deltas
    t  = round(st.session_state.temp, 1)
    h  = round(st.session_state.hum, 1)
    g  = round(st.session_state.gas, 1)
    dt = round(t - st.session_state.prev_temp, 1)
    dh = round(h - st.session_state.prev_hum, 1)
    dg = round(g - st.session_state.prev_gas, 1)

    a,b,c = st.columns(3)
    a.metric("Temperature (°C)", f"{t}°C", f"{dt:+}")
    b.metric("Humidity (%)", f"{h}%", f"{dh:+}")
    c.metric("Gas (PPM)", f"{g}", f"{dg:+}")

    # Status colors per spec
    # Temperature
    if   t < 30:  temp_color, temp_status = "#00ff88", "SAFE"
    elif t <= 35: temp_color, temp_status = "#ffa502", "HIGH"
    else:         temp_color, temp_status = "#ff4757", "CRITICAL"
    # Humidity
    if   h < 80:  hum_color, hum_status = "#00ff88", "NORMAL"
    else:         hum_color, hum_status = "#ffa502", "HIGH"
    # Gas
    if   g < 300: gas_color_status, gas_status = "#00ff88", "SAFE"
    elif g <= 400:gas_color_status, gas_status = "#ffa502", "ELEVATED"
    else:         gas_color_status, gas_status = "#ff4757", "DANGER"

    # Your upgrade: white ring for Gas gauge (ring is white, status chip follows spec color)
    gas_ring = "#FFFFFF"

    st.markdown('<div class="sensor-grid">', unsafe_allow_html=True)

    def sensor_card(icon, label, value_str, pct, ring_color, status_text, status_color):
        pct = max(0, min(100, int(pct)))
        st.markdown(
            f"""
            <div class="sensor-card">
              <div style="font-size:24px">{icon}</div>
              <div class="gauge" style="--ring-color:{ring_color};">
                <div class="gauge-ring" style="--val:{pct}; --ring-color:{ring_color};"></div>
                <div class="gauge-value">{value_str}</div>
              </div>
              <div class="gauge-label"><b>{label}</b></div>
              <div class="status-chip" style="color:{status_color}; border-color:{status_color}33">{status_text}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    temp_pct = (t - 20) / 20 * 100
    hum_pct  = h
    gas_pct  = (g - 100) / 400 * 100

    sensor_card("🌡", "Temperature", f"{t}°C", temp_pct, temp_color, temp_status, temp_color)
    sensor_card("💧", "Humidity",    f"{h}%",   hum_pct,  hum_color,  hum_status,  hum_color)
    sensor_card("💨", "Gas Level",   f"{g}ppm", gas_pct,  gas_ring,   gas_status,  gas_color_status)

    st.markdown('</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    # --- GPS & Device Condition ---
    lat, lon = st.session_state.gps["lat"], st.session_state.gps["lon"]
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("### GPS & Device Condition")
    m1, m2, m3 = st.columns(3)
    m1.metric("Latitude",  f"{lat:.4f}")
    m2.metric("Longitude", f"{lon:.4f}")
    m3.markdown('<div class="badge" style="color:#00ff88;"><span class="dot"></span> Normal</div>', unsafe_allow_html=True)

    fmap = folium.Map(location=[lat, lon], zoom_start=4, tiles="CartoDB dark_matter", control_scale=False)
    folium.CircleMarker(location=[lat, lon], radius=9, color="#00d4ff", fill=True, fill_opacity=0.6,
                        popup="Device Location", weight=2).add_to(fmap)
    st_folium(fmap, use_container_width=True, height=300)
    st.markdown('</div>', unsafe_allow_html=True)

# ---------------- Footer ----------------
st.markdown('<div class="footer">🔥 Real-time Data Simulation | 🗺 Live GPS Tracking | 📡 IoT Cloud Integration</div>', unsafe_allow_html=True)

# ---------------- Gentle auto-refresh ----------------
# Sensors/alerts/detections refresh handled every 3s; GPS every 5s
time.sleep(1)
st.rerun()
