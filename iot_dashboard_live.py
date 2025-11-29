# ================================
# Smart AI + IoT Cloud Dashboard
# (Merged, fixed, production-clean)
# ================================

import os, time, random, cv2, requests
import numpy as np
from datetime import datetime
from collections import deque
import streamlit as st
from google.cloud import vision
from streamlit_folium import st_folium
import folium

# --------- CONFIG ---------
st.set_page_config(layout="wide", page_title="IoT Dashboard")
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "key.json"  # service account key

# 👇 set to your phone’s IP Webcam endpoints
STREAM_URL = "http://192.168.1.8:8080/video"    # MJPEG stream
SHOT_URL   = "http://192.168.1.8:8080/shot.jpg" # still frame fallback

CONF_THRESHOLD  = 0.60
CALL_INTERVAL_S = 1.0
# --------------------------

# --------- CSS (no f-strings; wrapped; no var() to avoid leaks) ---------


st.markdown("""
<style>
.card{
  background:#141b2d;
  border:1px solid rgba(0,212,255,0.1);
  border-radius:16px;
  padding:16px;
  box-shadow:0 0 18px rgba(0,0,0,.25);
  transition: box-shadow .2s ease, transform .2s ease;
}
.card:hover{
  box-shadow:0 0 20px rgba(0,212,255,.15);
  transform: translateY(-1px);
}

.scroll-y{
  max-height:420px;
  overflow-y:auto;
  padding-right:6px;
}
.alert-item{
  background:rgba(255,255,255,0.02);
  border-left:6px solid #00d4ff;
  padding:10px 12px;
  border-radius:12px;
  margin-bottom:10px;
  border:1px solid rgba(0,212,255,0.1);
}
.alert-time{
  color:#8b92a8;
  font-size:12px;
  margin-top:4px;
}

.video-wrap{
  border:1px solid rgba(0,212,255,0.1);
  border-radius:16px;
  box-shadow:0 0 28px rgba(0,212,255,.18);
  overflow:hidden;
}

.sensor-grid{
  display:grid;
  grid-template-columns:repeat(3,minmax(180px,1fr));
  gap:14px;
  width:100%;
}
.sensor-card{
  background:#141b2d;
  border:1px solid rgba(0,212,255,0.1);
  border-radius:16px;
  padding:14px;
  display:flex;
  align-items:center;
  justify-content:center;
  flex-direction:column;
  gap:10px;
  transition: box-shadow .2s ease, transform .2s ease;
}
/* cursor glow */
.sensor-card:hover{
  box-shadow:0 0 24px rgba(0,212,255,.35);
  transform: translateY(-2px) scale(1.02);
}

.gauge{
  position:relative;
  width:160px;
  height:160px;
  border-radius:50%;
  background: radial-gradient(circle at 35% 35%, #0f152a, #0b1022);
  box-shadow: inset 0 0 16px rgba(0,0,0,0.6);
}
.gauge-ring{
  position:absolute;
  inset:10px;
  border-radius:50%;
  background:
    radial-gradient(circle at 50% 50%, rgba(0,0,0,0) 62%, rgba(0,0,0,.55) 64%, rgba(0,0,0,0) 66%),
    conic-gradient(var(--ring-color) calc(var(--val)*1%), rgba(255,255,255,0.08) 0);
  mask: radial-gradient(circle at 50% 50%, rgba(0,0,0,1) 62%, rgba(0,0,0,0) 63%);
  box-shadow: 0 0 24px rgba(0,212,255,0.12) inset;
}
.gauge-value{
  position:relative;
  z-index:2;
  font-family:'Orbitron',sans-serif;
  font-size:28px;
  color:#00d4ff;
}
.gauge-label{
  color:#8b92a8;
  font-weight:600;
}

.footer{
  margin-top:10px;
  color:#8b92a8;
  text-align:center;
  font-size:12px;
}
</style>
""", unsafe_allow_html=True)


st.markdown("""
<div class="header-wrap">
  <div>
    <div class="title-grad">Smart AI + IoT Cloud Dashboard</div>
    <div class="subtitle">Real-time monitoring and analytics</div>
  </div>
  <div class="live-indicator"><span class="dot"></span> Live</div>
</div>
""", unsafe_allow_html=True)

# --------- STATE ---------
if "alerts" not in st.session_state:
    st.session_state.alerts = deque(maxlen=50)
if "det_log" not in st.session_state:
    st.session_state.det_log = deque(maxlen=10)
if "last_boxes" not in st.session_state:
    st.session_state.last_boxes = []
if "last_call" not in st.session_state:
    st.session_state.last_call = 0.0
if "latency" not in st.session_state:
    st.session_state.latency = 0.0
if "temp" not in st.session_state:
    st.session_state.temp = random.uniform(20, 40)
if "hum" not in st.session_state:
    st.session_state.hum = random.uniform(40, 90)
if "gas" not in st.session_state:
    st.session_state.gas = random.uniform(100, 500)
if "gps" not in st.session_state:
    st.session_state.gps = {"lat": 0.0, "lon": 0.0}
if "last_gps" not in st.session_state:
    st.session_state.last_gps = 0.0
if "last_sensor" not in st.session_state:
    st.session_state.last_sensor = 0.0

# --------- HELPERS ---------
def grab_frame():
    """Try /video; if fails, fallback to /shot.jpg."""
    cap = cv2.VideoCapture(STREAM_URL)
    ok, frame = cap.read()
    cap.release()
    if ok and frame is not None:
        return frame
    try:
        r = requests.get(SHOT_URL, timeout=2)
        if r.status_code == 200:
            data = np.frombuffer(r.content, dtype=np.uint8)
            img = cv2.imdecode(data, cv2.IMREAD_COLOR)
            return img
    except Exception:
        pass
    return None

# --------- LAYOUT ---------
# Make the middle (video) column larger
col1, col2, col3 = st.columns([1.0, 1.8, 1.2], gap="large")

# ===== LEFT: Alerts =====
with col1:
    st.markdown('<div class="card"><h3>Alerts</h3><div class="scroll-y">', unsafe_allow_html=True)
    for icon, msg, ts, color in list(st.session_state.alerts)[::-1]:
        st.markdown(
            f"""<div class="alert-item" style="border-left-color:{color};">
                   <b>{msg}</b><div class="alert-time">{ts}</div>
                </div>""",
            unsafe_allow_html=True,
        )
    st.markdown('</div></div>', unsafe_allow_html=True)

# ===== MIDDLE: Live Video + Detections + Log =====
with col2:
    st.markdown('<div class="card"><h3>Live Video</h3>', unsafe_allow_html=True)
    video_ph = st.empty()
    latency_ph = st.empty()

    frame = grab_frame()
    if frame is None:
        st.error("❌ Camera not reachable. Open IP Webcam → Start Server → verify IPv4.\n"
                 f"Test in browser: {STREAM_URL}  or  {SHOT_URL}")
    else:
        # throttle Cloud Vision calls
        now = time.time()
        if now - st.session_state.last_call >= CALL_INTERVAL_S:
            client = vision.ImageAnnotatorClient()
            ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
            if ok:
                img = vision.Image(content=buf.tobytes())
                t0 = time.time()
                resp = client.object_localization(image=img)
                st.session_state.latency = time.time() - t0
                if not resp.error.message:
                    st.session_state.last_boxes = resp.localized_object_annotations
                    for o in st.session_state.last_boxes:
                        if o.score >= CONF_THRESHOLD:
                            ts = datetime.now().strftime("%H:%M:%S")
                            conf = round(o.score * 100, 1)
                            st.session_state.det_log.append((ts, o.name, conf))
                            st.session_state.alerts.append(("👁", f"{o.name} {conf}%", ts, "#00d4ff"))
                else:
                    st.error(resp.error.message)
            st.session_state.last_call = now

        # draw boxes
        h, w, _ = frame.shape
        for obj in st.session_state.last_boxes:
            if obj.score < CONF_THRESHOLD:
                continue
            xs = [int(v.x * w) for v in obj.bounding_poly.normalized_vertices]
            ys = [int(v.y * h) for v in obj.bounding_poly.normalized_vertices]
            x1, y1, x2, y2 = min(xs), min(ys), max(xs), max(ys)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 212, 255), 2)
            cv2.putText(frame, f"{obj.name} {obj.score*100:.1f}%", (x1, max(18, y1 - 6)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 212, 255), 2)

        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        st.markdown('<div class="video-wrap">', unsafe_allow_html=True)
        video_ph.image(frame_rgb, channels="RGB", use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
        latency_ph.metric("API Latency (s)", f"{st.session_state.latency:.2f}")
    st.markdown('</div>', unsafe_allow_html=True)

    # detection log
    st.markdown('<div class="card"><h3>Detection Log</h3>', unsafe_allow_html=True)
    for ts, obj, conf in list(st.session_state.det_log)[::-1]:
        st.markdown(
            f"""<div class="alert-item" style="border-left-color:#00d4ff;">
                   <div><b>{obj}</b> — {conf}%</div>
                   <div class="alert-time">{ts}</div>
                </div>""",
            unsafe_allow_html=True,
        )
    st.markdown('</div>', unsafe_allow_html=True)

# ===== RIGHT: Sensors + GPS =====
with col3:
    # sensor updates every ~3s (simulated)
    if time.time() - st.session_state.last_sensor >= 3.0:
        st.session_state.temp = max(20, min(40, st.session_state.temp + random.uniform(-0.6, 0.6)))
        st.session_state.hum  = max(40, min(90, st.session_state.hum  + random.uniform(-2.0, 2.0)))
        st.session_state.gas  = max(100, min(500, st.session_state.gas + random.uniform(-15, 15)))
        st.session_state.last_sensor = time.time()

    temp = round(st.session_state.temp, 1)
    hum  = round(st.session_state.hum, 1)
    gas  = round(st.session_state.gas, 1)

    # ring color logic; Gas ring forced to WHITE as requested
    temp_color = "#00ff88" if temp < 30 else ("#ffa502" if temp <= 35 else "#ff4757")
    hum_color  = "#00ff88" if hum < 80 else "#ffa502"
    gas_color  = "#FFFFFF"  # white

    st.markdown('<div class="card"><h3>Sensors</h3><div class="sensor-grid">', unsafe_allow_html=True)

    def sensor_card(icon, label, value_str, pct, ring_color):
        pct = max(0, min(100, int(pct)))
        st.markdown(f"""
        <div class="sensor-card">
          <div style="font-size:24px">{icon}</div>
          <div class="gauge" style="--ring-color:{ring_color};">
            <div class="gauge-ring" style="--val:{pct}; --ring-color:{ring_color};"></div>
            <div class="gauge-value">{value_str}</div>
          </div>
          <div class="gauge-label"><b>{label}</b></div>
        </div>
        """, unsafe_allow_html=True)

    temp_pct = (temp - 20) / 20 * 100
    hum_pct  = hum
    gas_pct  = (gas - 100) / 400 * 100

    sensor_card("🌡", "Temperature (°C)", f"{temp}°C", temp_pct, temp_color)
    sensor_card("💧", "Humidity (%)",     f"{hum}%",   hum_pct,  hum_color)
    sensor_card("💨", "Gas Level",        f"{gas}ppm", gas_pct,  gas_color)
    st.markdown('</div></div>', unsafe_allow_html=True)

    # GPS every 5s (ISS API)
    if time.time() - st.session_state.last_gps >= 5.0:
        try:
            r = requests.get("https://api.wheretheiss.at/v1/satellites/25544", timeout=5)
            if r.status_code == 200:
                data = r.json()
                st.session_state.gps = {"lat": float(data.get("latitude", 0.0)),
                                        "lon": float(data.get("longitude", 0.0))}
        except Exception:
            pass
        st.session_state.last_gps = time.time()

    lat, lon = st.session_state.gps["lat"], st.session_state.gps["lon"]

    st.markdown('<div class="card"><h3>GPS & Device Condition</h3>', unsafe_allow_html=True)
    fmap = folium.Map(location=[lat, lon], zoom_start=4, tiles="CartoDB dark_matter", control_scale=False)
    folium.CircleMarker(location=[lat, lon], radius=9, color="#00d4ff",
                        fill=True, fill_opacity=0.6, popup="Device Location", weight=2).add_to(fmap)
    st_folium(fmap, use_container_width=True, height=300)
    st.markdown('</div>', unsafe_allow_html=True)

# --------- Footer & gentle refresh ---------
st.markdown('<div class="footer">🔥 Real-time Object Detection | 🗺 Live GPS Tracking | 📡 IoT Cloud Integration</div>', unsafe_allow_html=True)

time.sleep(1)
st.rerun()
