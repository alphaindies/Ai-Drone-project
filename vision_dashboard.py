# ============================================================
# Smart AI + IoT Vision Dashboard  (Steel-Blue Professional)
# ============================================================

import os, time, cv2, random
from datetime import datetime
import streamlit as st
from google.cloud import vision

# --- CONFIGURATION ---
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "key.json"
STREAM_URL = "http://192.0.0.4:8080/video"   # 👈 Change to your phone's IP
CALL_INTERVAL = 1.0
CONF_THRESHOLD = 0.6

st.set_page_config(page_title="Smart AI + IoT Dashboard", layout="wide")

# --- CSS STYLING ---
st.markdown("""
<link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@600&family=Exo+2:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{
  --bg1:#0A101E; --bg2:#132C46; --steel:#1A2740;
  --ink:#E0E6F1; --muted:#9EB8C2; --neon:#2DF2FF;
}
html, body, [data-testid="stAppViewContainer"]{
  background:linear-gradient(135deg,var(--bg1),var(--bg2));
  color:var(--ink); font-family:'Exo 2',sans-serif;
}
h1,h2,h3,.title{font-family:'Orbitron',sans-serif;letter-spacing:0.5px;}
.header{
  border-radius:16px;padding:18px 24px;
  background:linear-gradient(90deg,rgba(45,242,255,0.08),rgba(45,242,255,0.02));
  border:1px solid rgba(173,216,230,0.15);
  box-shadow:0 0 24px rgba(45,242,255,0.15);
}
.neon{color:var(--neon);text-shadow:0 0 10px var(--neon),0 0 24px rgba(45,242,255,0.6);}
.panel{
  background:linear-gradient(180deg,rgba(10,16,30,0.8),rgba(19,44,70,0.6));
  border:1px solid rgba(173,216,230,0.12);
  border-radius:16px;box-shadow:inset 0 0 24px rgba(0,0,0,0.35),0 0 24px rgba(28,147,204,0.15);
  padding:16px;margin-bottom:50px;
}
.video-wrap{
  border-radius:16px;overflow:hidden;
  border:1px solid rgba(173,216,230,0.18);
  box-shadow:0 0 28px rgba(45,242,255,0.18);
  transition:box-shadow .25s ease,transform .25s ease;
}
.video-wrap:hover{box-shadow:0 0 40px rgba(45,242,255,0.28);transform:translateY(-1px);}
.alert-item{
  background:linear-gradient(180deg,rgba(26,39,64,0.9),rgba(10,16,30,0.8));
  border:1px solid rgba(173,216,230,0.12);
  border-left:4px solid var(--neon);
  border-radius:12px;padding:10px 12px;margin-bottom:10px;
  box-shadow:0 0 12px rgba(45,242,255,0.12);
}
.alert-time{color:var(--muted);font-size:12px;}
/* Sensor Box */
.sensor-box{
  margin-top:40px;
  border-radius:16px;
  padding:20px;
  background:linear-gradient(180deg,rgba(10,16,30,0.85),rgba(19,44,70,0.65));
  border:1px solid rgba(173,216,230,0.12);
  box-shadow:0 0 20px rgba(45,242,255,0.1);
}
.sensors{display:flex;gap:28px;flex-wrap:wrap;justify-content:center;margin-top:10px;}
.sensor{
  position:relative;width:180px;height:180px;border-radius:50%;
  background:radial-gradient(circle at 30% 30%,#0E1A2C,var(--steel));
  box-shadow:inset 0 0 14px rgba(0,0,0,0.55),0 0 18px rgba(45,242,255,0.18);
  display:flex;align-items:center;justify-content:center;
}
.sensor::before{
  content:"";position:absolute;inset:-6px;border-radius:50%;
  border:3px solid var(--ring);
  filter:drop-shadow(0 0 16px var(--ring)) drop-shadow(0 0 40px rgba(45,242,255,0.2));
  animation:halo 4.5s ease-in-out infinite;
}
@keyframes halo{0%,100%{opacity:.55;}50%{opacity:1;}}
.sensor .ring{
  position:absolute;inset:10px;border-radius:50%;
  background:radial-gradient(circle at 50% 50%,rgba(0,0,0,0) 62%,rgba(0,0,0,.5) 64%,rgba(0,0,0,0) 66%),
             conic-gradient(var(--ring) calc(var(--val)*1%),rgba(120,135,155,0.25) 0);
  mask:radial-gradient(circle at 50% 50%,rgba(0,0,0,1) 62%,rgba(0,0,0,0) 63%);
}
.sensor .value{position:relative;z-index:2;font-family:'Orbitron',sans-serif;font-size:30px;color:var(--neon);}
.sensor .label{position:absolute;bottom:-34px;width:100%;text-align:center;color:var(--muted);font-weight:600;}
.sensor.temp{--ring:#FF5555;}   /* red */
.sensor.hum{--ring:#00FF99;}    /* green */
.sensor.gas{--ring:#FFA500;}    /* orange */
/* Geolocation Box */
.geo-box{
  margin-top:25px;
  border-radius:12px;
  padding:14px;
  background:linear-gradient(180deg,rgba(19,44,70,0.7),rgba(10,16,30,0.8));
  border:1px solid rgba(173,216,230,0.15);
  color:#BFE9FF;
}
</style>
""", unsafe_allow_html=True)

# --- HEADER ---
st.markdown("<div class='header'><h2 class='neon'>☁️ Smart AI + IoT Dashboard — Steel Blue</h2></div>", unsafe_allow_html=True)
st.write("")

# --- LAYOUT ---
left, right = st.columns([1, 2], gap="large")

# ---------------- LEFT PANEL ----------------
with left:
    # Alerts
    st.markdown("<div class='panel'><h3 class='title'>🔔 Alerts</h3>", unsafe_allow_html=True)
    if "alerts" not in st.session_state:
        st.session_state.alerts = []
    for ts, lbl, conf in reversed(st.session_state.alerts[-10:]):
        st.markdown(f"<div class='alert-item'><b class='neon'>{lbl}</b> — {conf:.1f}%"
                    f"<div class='alert-time'>{ts}</div></div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    # Sensor Box
    st.markdown("<div class='sensor-box'><h3 class='title'>🧪 Sensors</h3>", unsafe_allow_html=True)
    temp = round(random.uniform(24,32),1)
    hum  = random.randint(55,75)
    gas  = random.randint(120,210)
    temp_pct = min(max(int((temp-20)/20*100), 0), 100)
    hum_pct  = min(max(int(hum), 0), 100)
    gas_pct  = min(max(int((gas-100)/150*100), 0), 100)

    sensors_html = f"""
    <div class="sensors">
      <div class="sensor temp">
        <div class="ring" style="--val:{temp_pct};"></div>
        <div class="value">{temp}°C</div>
        <div class="label">Temperature</div>
      </div>
      <div class="sensor hum">
        <div class="ring" style="--val:{hum_pct};"></div>
        <div class="value">{hum}%</div>
        <div class="label">Humidity</div>
      </div>
      <div class="sensor gas">
        <div class="ring" style="--val:{gas_pct};"></div>
        <div class="value">{gas}</div>
        <div class="label">Gas Level</div>
      </div>
    </div>
    """
    st.markdown(sensors_html, unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    # Geolocation Box
    st.markdown(f"<div class='geo-box'><b>📍 Drone Location</b><br>"
                f"Latitude: 13.0827° N<br>Longitude: 80.2707° E<br>"
                f"Altitude: 120 m</div>", unsafe_allow_html=True)

# ---------------- RIGHT PANEL ----------------
with right:
    st.markdown("<div class='panel'><h3 class='title'>🎥 Live Object Detection</h3>", unsafe_allow_html=True)
    video_ph = st.empty()
    latency_ph = st.empty()

    client = vision.ImageAnnotatorClient()
    cap = cv2.VideoCapture(STREAM_URL)
    if not cap.isOpened():
        st.error("❌ Camera not reachable. Check IP and Wi-Fi.")
        st.stop()

    if "log" not in st.session_state:
        st.session_state.log = []

    last_call = 0.0
    last_latency = 0.0
    detections = []

    while True:
        ok, frame = cap.read()
        if not ok:
            st.warning("No frame captured – retrying…")
            time.sleep(0.3)
            continue

        now = time.time()
        if now - last_call >= CALL_INTERVAL:
            ok, buf = cv2.imencode(".jpg", frame)
            if ok:
                img = vision.Image(content=buf.tobytes())
                t0 = time.time()
                resp = client.object_localization(image=img)
                last_latency = time.time() - t0
                if not resp.error.message:
                    detections = resp.localized_object_annotations
                    for o in detections:
                        if o.score >= CONF_THRESHOLD:
                            st.session_state.alerts.append((datetime.now().strftime("%H:%M:%S"), o.name, o.score*100))
                            st.session_state.log.append((datetime.now().strftime("%H:%M:%S"), o.name, o.score*100))
                            if len(st.session_state.log) > 10:
                                st.session_state.log.clear()
                else:
                    st.error(resp.error.message)
            last_call = now

        # Draw bounding boxes
        h, w, _ = frame.shape
        for obj in detections:
            xs = [int(v.x*w) for v in obj.bounding_poly.normalized_vertices]
            ys = [int(v.y*h) for v in obj.bounding_poly.normalized_vertices]
            x1, y1, x2, y2 = min(xs), min(ys), max(xs), max(ys)
            cv2.rectangle(frame, (x1,y1), (x2,y2), (170,250,255), 2)
            cv2.putText(frame, f"{obj.name} {obj.score*100:.1f}%", (x1, max(18,y1-8)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (170,250,255), 2)

        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        st.markdown("<div class='video-wrap'>", unsafe_allow_html=True)
        video_ph.image(frame_rgb, channels="RGB", use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)
        latency_ph.metric("API Latency (s)", f"{last_latency:.2f}")

        # Detection log under video
        st.markdown("<div class='panel'><h3 class='title'>📜 Detection Log</h3>", unsafe_allow_html=True)
        for t,n,c in reversed(st.session_state.log):
            st.markdown(f"<div class='alert-item'><b>{n}</b> — {c:.1f}%<div class='alert-time'>{t}</div></div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

        time.sleep(0.05)
