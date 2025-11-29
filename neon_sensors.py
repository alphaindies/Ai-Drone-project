import streamlit as st
import random, time

st.set_page_config(page_title="Neon Sensor Demo", layout="wide")

# --- fonts & global CSS ---
st.markdown("""
<link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@500&family=Exo+2:wght@400&display=swap" rel="stylesheet">
<style>
body {
  background: linear-gradient(135deg, #0A101E, #132C46);
  color: #E0E6F1;
  font-family: 'Exo 2', sans-serif;
}
h1 {
  text-align:center;
  font-family:'Orbitron', sans-serif;
  color:#2DF2FF;
  text-shadow:0 0 10px #2DF2FF,0 0 30px #2DF2FF;
}
.sensor-wrap{
  display:flex;
  justify-content:center;
  gap:80px;
  margin-top:60px;
  flex-wrap:wrap;
}
.sensor{
  position:relative;
  width:180px; height:180px;
  border-radius:50%;
  background:radial-gradient(circle at 30% 30%, #1A233A, #0B1120);
  box-shadow:0 0 20px rgba(45,242,255,0.4), inset 0 0 10px #061727;
  display:flex;
  align-items:center;
  justify-content:center;
  transition:0.3s;
}
.sensor::before{
  content:"";
  position:absolute;
  top:-5px; left:-5px; right:-5px; bottom:-5px;
  border-radius:50%;
  border:4px solid var(--glow);
  box-shadow:0 0 25px var(--glow);
  animation:pulse 4s ease-in-out infinite;
}
@keyframes pulse{
  0%,100%{box-shadow:0 0 10px var(--glow);}
  50%{box-shadow:0 0 25px var(--glow);}
}
.sensor-value{
  font-family:'Orbitron', sans-serif;
  font-size:32px;
  color:var(--glow);
}
.sensor-label{
  position:absolute;
  bottom:-40px;
  width:100%;
  text-align:center;
  font-size:18px;
  color:#9EB8C2;
  font-family:'Exo 2', sans-serif;
}
.sensor:hover{
  transform:scale(1.05);
  box-shadow:0 0 40px var(--glow);
}
</style>
""", unsafe_allow_html=True)

# --- dynamic values (simulated) ---
temp = round(random.uniform(24, 31),1)
hum  = random.randint(55,72)
gas  = random.randint(100,210)

# --- layout ---
st.markdown("<h1>☁️ Smart IoT Sensor Rings</h1>", unsafe_allow_html=True)

st.markdown(f"""
<div class="sensor-wrap">
  <div class="sensor" style="--glow:#FF5F5F;">
      <div class="sensor-value">{temp}°C</div>
      <div class="sensor-label">Temperature</div>
  </div>

  <div class="sensor" style="--glow:#00E6FF;">
      <div class="sensor-value">{hum}%</div>
      <div class="sensor-label">Humidity</div>
  </div>

  <div class="sensor" style="--glow:#FFA500;">
      <div class="sensor-value">{gas}</div>
      <div class="sensor-label">Gas Level</div>
  </div>
</div>
""", unsafe_allow_html=True)
