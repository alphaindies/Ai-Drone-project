import os
import time
import random
import cv2
import requests
import numpy as np
from datetime import datetime
from collections import deque
import streamlit as st
from google.cloud import vision
from streamlit_folium import st_folium
import folium

# ----------------- CONFIG -----------------
st.set_page_config(layout="wide", page_title="IoT Dashboard")
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "key.json"

STREAM_URL = "http://10.250.62.103:8080/video"
SHOT_URL = "http://10.250.62.103:8080/shot.jpg"

# ----------------- STATE -----------------
if "alerts" not in st.session_state:
    st.session_state.alerts = deque(maxlen=60)
if "det_log" not in st.session_state:
    st.session_state.det_log = deque(maxlen=10)
if "log_cleared" not in st.session_state:
    st.session_state.log_cleared = False
if "last_boxes" not in st.session_state:
    st.session_state.last_boxes = []
if "latency" not in st.session_state:
    st.session_state.latency = 0.0
if "last_sensor" not in st.session_state:
    st.session_state.last_sensor = 0.0
if "gps" not in st.session_state:
    st.session_state.gps = {"lat": 0.0, "lon": 0.0}
if "last_gps" not in st.session_state:
    st.session_state.last_gps = 0.0

# ----------------- CSS -----------------
st.markdown("""
<link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@600;700&family=Exo+2:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{
  --bg:#0a0e27; --card:#141b2d; --accent:#00d4ff; --green:#00ff88;
  --muted:#8b92a8; --text:#e0e6ed; --border:rgba(0,212,255,0.1);
}
html, body, [data-testid="stAppViewContainer"]{
  background:var(--bg); color:var(--text); font-family:'Exo 2',sans-serif;
}
h1,h2,h3,.title{ font-family:'Orbitron',sans-serif; letter-spacing:.5px; }
.header-wrap{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:12px;}
.title-grad{font-size:28px;font-weight:700;background:linear-gradient(90deg,#00d4ff,#00ff88);
-webkit-background-clip:text;background-clip:text;color:transparent;}
.subtitle{color:var(--muted);margin-top:-6px;}
.live-badge{display:inline-flex;align-items:center;gap:8px;padding:6px 12px;border-radius:999px;border:1px solid var(--border);
background:rgba(0,212,255,0.06);color:var(--green);}
.dot{width:10px;height:10px;border-radius:50%;display:inline-block;background:var(--green);box-shadow:0 0 12px var(--green);}

.card{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:16px;
box-shadow:0 0 18px rgba(0,0,0,.25);}
.scroll-y{max-height:420px;overflow-y:auto;padding-right:6px;}
.alert-item{background:rgba(255,255,255,0.02);border-left:6px solid var(--accent);padding:10px 12px;
border-radius:12px;margin-bottom:10px;border:1px solid var(--border);}
.alert-time{color:var(--muted);font-size:12px;margin-top:4px;}
.video-wrap{border:1px solid var(--border);border-radius:16px;box-shadow:0 0 28px rgba(0,212,255,.18);overflow:hidden;}
.rtsp-box{position:relative;width:100%;aspect-ratio:16/9;border-radius:16px;overflow:hidden;
background:linear-gradient(135deg,#1a1f3a,#0a0e27);border:1px solid var(--border);
box-shadow:0 0 28px rgba(0,212,255,.18);display:flex;align-items:center;justify-content:center;
flex-direction:column;gap:8px;color:var(--muted);}
.sensor-grid{display:grid;grid-template-columns:repeat(3,minmax(200px,1fr));gap:14px;width:100%;}
.sensor-card{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:14px;
display:flex;align-items:center;justify-content:center;flex-direction:column;gap:10px;}
.gauge{position:relative;width:170px;height:170px;border-radius:50%;
background:radial-gradient(circle at 35% 35%,#0f152a,#0b1022);
box-shadow:inset 0 0 16px rgba(0,0,0,.6);}
.gauge-ring{position:absolute;inset:10px;border-radius:50%;
background:radial-gradient(circle at 50% 50%,rgba(0,0,0,0) 62%,rgba(0,0,0,.55) 64%,rgba(0,0,0,0) 66%),
conic-gradient(var(--ring-color) calc(var(--val)*1%),rgba(255,255,255,0.08) 0);
mask:radial-gradient(circle at 50% 50%,rgba(0,0,0,1) 62%,rgba(0,0,0,0) 63%);
box-shadow:0 0 24px rgba(0,212,255,.12) inset;}
.gauge-value{position:relative;z-index:2;font-family:'Orbitron',sans-serif;font-size:28px;color:var(--accent);}
.gauge-label{color:var(--muted);font-weight:600;}
.footer{margin-top:10px;color:var(--muted);text-align:center;font-size:12px;}
</style>
""", unsafe_allow_html=True)

# ----------------- HEADER -----------------
st.markdown("""
<div class="header-wrap">
  <div>
    <div class="title-grad">Smart AI + IoT Cloud Dashboard</div>
    <div class="subtitle">Real-time monitoring and analytics</div>
  </div>
  <div class="live-badge"><span class="dot"></span> Live</div>
</div>
""", unsafe_allow_html=True)

# ----------------- HELPERS -----------------
def grab_frame():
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
    except:
        pass
    return None

def fetch_gps():
    try:
        r = requests.get("https://api.wheretheiss.at/v1/satellites/25544", timeout=5)
        if r.status_code == 200:
            d = r.json()
            return float(d["latitude"]), float(d["longitude"]), True
    except:
        pass
    return st.session_state.gps["lat"], st.session_state.gps["lon"], False

# ----------------- LAYOUT -----------------
col1, col2, col3 = st.columns([1.0, 1.9, 1.2], gap="large")

# -------- ALERTS --------
with col1:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("### Alerts")
    st.markdown('<div class="scroll-y">', unsafe_allow_html=True)
    for icon, msg, ts in list(st.session_state.alerts)[-10:][::-1]:
        st.markdown(
            f'<div class="alert-item"><b>{icon} {msg}</b><div class="alert-time">{ts}</div></div>',
            unsafe_allow_html=True)
    st.markdown('</div></div>', unsafe_allow_html=True)

# -------- VIDEO + DETECTION LOG --------
with col2:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("### Live Video Stream")

    frame = grab_frame()
    if frame is not None:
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
                    if o.score >= 0.6:
                        ts = datetime.now().strftime("%H:%M:%S")
                        st.session_state.det_log.append((ts, o.name, round(o.score * 100, 1)))
                        st.session_state.alerts.append(("👁", f"{o.name} {round(o.score * 100, 1)}%", ts))
                        if len(st.session_state.det_log) >= 10:
                            st.session_state.det_log.clear()
                            st.session_state.log_cleared = True
                            time.sleep(2)
                            st.session_state.log_cleared = False
            h, w, _ = frame.shape
            for obj in st.session_state.last_boxes:
                if obj.score < 0.6: continue
                xs = [int(v.x * w) for v in obj.bounding_poly.normalized_vertices]
                ys = [int(v.y * h) for v in obj.bounding_poly.normalized_vertices]
                x1, y1, x2, y2 = min(xs), min(ys), max(xs), max(ys)
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 212, 255), 2)
                cv2.putText(frame, f"{obj.name} {obj.score * 100:.1f}%", (x1, max(20, y1 - 6)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 212, 255), 2)
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        st.image(frame_rgb, channels="RGB", use_container_width=True)
    else:
        st.markdown("""
        <div class="rtsp-box">
        <div>📹 RTSP Stream Placeholder</div>
        <div>Camera not reachable</div>
        </div>""", unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("### Detection Log")
    if st.session_state.log_cleared:
        st.info("🧹 Log refreshed")
    else:
        for ts, obj, conf in list(st.session_state.det_log)[::-1]:
            st.markdown(f'<div class="alert-item"><b>{obj}</b> - {conf}%<div class="alert-time">{ts}</div></div>',
                        unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

# -------- SENSORS + GPS --------
with col3:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("### Sensors")
    t = random.uniform(20, 40)
    h = random.uniform(40, 90)
    g = random.uniform(100, 500)
    st.metric("Temperature", f"{t:.1f} °C")
    st.metric("Humidity", f"{h:.1f} %")
    st.metric("Gas", f"{g:.1f} PPM")
    st.markdown('</div>', unsafe_allow_html=True)

    if time.time() - st.session_state.last_gps >= 5:
        lat, lon, _ = fetch_gps()
        st.session_state.gps = {"lat": lat, "lon": lon}
        st.session_state.last_gps = time.time()

    lat, lon = st.session_state.gps["lat"], st.session_state.gps["lon"]
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("### GPS & Device Condition")
    m1, m2, m3 = st.columns(3)
    m1.metric("Latitude", f"{lat:.4f}")
    m2.metric("Longitude", f"{lon:.4f}")
    m3.markdown('<div class="live-badge" style="color:#00ff88;"><span class="dot" style="animation:none;"></span> Normal</div>',
                unsafe_allow_html=True)
    fmap = folium.Map(location=[lat, lon], zoom_start=4, tiles="CartoDB dark_matter")
    folium.CircleMarker(location=[lat, lon], radius=9, color="#00d4ff", fill=True,
                        fill_opacity=0.6, popup="Device Location").add_to(fmap)
    st_folium(fmap, use_container_width=True, height=300)
    st.markdown('</div>', unsafe_allow_html=True)

# -------- FOOTER --------
st.markdown('<div class="footer">🔥 Real-time Object Detection | 🗺 Live GPS Tracking | 📡 IoT Cloud Integration</div>',
            unsafe_allow_html=True)
