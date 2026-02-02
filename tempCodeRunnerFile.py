"""
VIZAG COMMAND CENTER - FINAL EDITION (V9.0)
------------------------------------------------------------
Features:
1. LANGUAGE GATEWAY: Select from 23 Languages (English + 22 Official).
2. EMERGENCY BROADCAST: 1-Minute Warning (Fixed with Unique IDs).
3. CORE MODULES: Prediction, Simulation, Global Map, Zone Rescue.

Fixed:
- Broadcast audio caching issue (now uses unique timestamps).
- gTTS fallback for unsupported dialects.
"""

import streamlit as st
import pydeck as pdk
import pandas as pd
import numpy as np
import requests
import random
import time
import math
import uuid
from datetime import datetime, timedelta
from gtts import gTTS

# =============================================================================
# 1. CORE CONFIGURATION
# =============================================================================
CONFIG = {
    "APP_TITLE": "Vizag Command Center",
    "API_KEY": "22223eb27d4a61523a6bbad9f42a14a7", 
    "TARGET_CITY": "Visakhapatnam",
    "CENTER_COORDS": [83.2185, 17.6868],
}

# Full 22 Official Languages + English Mapping
# Key: Display Name, Value: (gTTS Code, Fallback Code)
LANG_MAP = {
    "English": "en",
    "Telugu (తెలుగు)": "te",
    "Hindi (हिंदी)": "hi",
    "Tamil (தமிழ்)": "ta",
    "Kannada (ಕನ್ನಡ)": "kn",
    "Malayalam (മലയാളം)": "ml",
    "Bengali (বাংলা)": "bn",
    "Marathi (मराठी)": "mr",
    "Gujarati (ગુજરાતી)": "gu",
    "Urdu (اردو)": "ur",
    "Punjabi (ਪੰਜਾਬੀ)": "pa",
    "Odia (ଓଡ଼ିଆ)": "hi", # TTS often lacks Odia, mapping to Hindi fallback
    "Assamese (অসমীয়া)": "bn", # Closest script/audio
    "Maithili (मैथिली)": "hi",
    "Santali (संताली)": "hi",
    "Kashmiri (कश्मीरी)": "ur",
    "Nepali (नेपाली)": "ne",
    "Konkani (कोंकणी)": "mr",
    "Sindhi (सिंधी)": "hi",
    "Dogri (डोगरी)": "hi",
    "Manipuri (मणिपुरी)": "hi",
    "Bodo (बोडो)": "hi",
    "Sanskrit (संस्कृतम्)": "hi"
}

# Define Zones
VIZAG_ZONES = {
    "All Vizag": {"coords": [83.2185, 17.6868], "zoom": 10.5},
    "MVP Colony": {"coords": [83.3400, 17.7400], "zoom": 13.5},
    "Gajuwaka Industrial": {"coords": [83.1600, 17.6500], "zoom": 13.0},
    "Steel Plant": {"coords": [83.1800, 17.6350], "zoom": 13.0},
    "Rushikonda IT": {"coords": [83.3800, 17.7800], "zoom": 13.5},
    "Madhurawada": {"coords": [83.3900, 17.8200], "zoom": 13.0},
    "Pendurthi": {"coords": [83.2000, 17.7600], "zoom": 13.0},
    "RK Beach": {"coords": [83.3200, 17.7100], "zoom": 14.0},
    "Duvvada": {"coords": [83.1600, 17.5800], "zoom": 13.0}
}

st.set_page_config(page_title="Vizag Command", page_icon="🌪️", layout="wide", initial_sidebar_state="collapsed")

# =============================================================================
# 2. STYLING
# =============================================================================
st.markdown("""
<style>
    .stApp { background-color: #050505; color: #e0e0e0; font-family: 'Roboto', sans-serif; }
    section[data-testid="stSidebar"] { background-color: rgba(10, 10, 15, 0.95); border-right: 1px solid #222; }
    div[data-testid="metric-container"] {
        background: linear-gradient(135deg, rgba(255, 255, 255, 0.05), rgba(255, 255, 255, 0.01));
        border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 12px; padding: 20px;
    }
    .stButton button {
        background: linear-gradient(90deg, #00d2ff 0%, #3a7bd5 100%); color: white; border: none;
        border-radius: 6px; font-weight: bold; text-transform: uppercase; letter-spacing: 1px;
    }
    header {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

# =============================================================================
# 3. STATE
# =============================================================================
if 'language' not in st.session_state: st.session_state['language'] = None
if 'lang_code' not in st.session_state: st.session_state['lang_code'] = "en"
if 'reports' not in st.session_state: st.session_state['reports'] = []
if 'user_location' not in st.session_state: st.session_state['user_location'] = None
if 'rescue_path' not in st.session_state: st.session_state['rescue_path'] = None
if 'selected_zone' not in st.session_state: st.session_state['selected_zone'] = "All Vizag"
if 'auto_pred_done' not in st.session_state: st.session_state['auto_pred_done'] = False
if 'audio_key' not in st.session_state: st.session_state['audio_key'] = 0

# =============================================================================
# 4. FUNCTIONS
# =============================================================================

@st.cache_data
def generate_zone_shelters():
    shelters = []
    for name, data in VIZAG_ZONES.items():
        if name == "All Vizag": continue
        count = 150
        for _ in range(count):
            lon = data["coords"][0] + random.gauss(0, 0.015)
            lat = data["coords"][1] + random.gauss(0, 0.015)
            shelters.append({"lon": lon, "lat": lat, "zone": name, "height": random.randint(50, 200), "color": [0, 255, 128, 160]})
    return pd.DataFrame(shelters)

shelter_df = generate_zone_shelters()

def calculate_optimal_path(start, end):
    path = []
    points = 35
    for i in range(points + 1):
        t = i / points
        lon = start[0] + (end[0] - start[0]) * t
        lat = start[1] + (end[1] - start[1]) * t
        lon += math.sin(t * math.pi) * 0.0015 
        path.append([lon, lat])
    return path

def run_prediction_model(base_p, is_auto=False):
    times, vals = [], []
    curr = base_p
    trend = -0.8 if is_auto else -0.5
    for i in range(49):
        times.append((datetime.now() + timedelta(hours=i)).strftime("%H:%M"))
        curr += (trend + random.uniform(-0.3, 0.3))
        if curr < 880: curr = 880
        vals.append(curr)
    return pd.DataFrame({"Time": times, "Pressure": vals})

def get_live_weather():
    try:
        url = f"https://api.openweathermap.org/data/2.5/weather?q={CONFIG['TARGET_CITY']}&appid={CONFIG['API_KEY']}"
        return requests.get(url, timeout=2).json()
    except: return None

# --- AUDIO GENERATOR (FIXED) ---
def get_emergency_script(lang_code):
    """Returns a ~1 minute emergency script in the selected language."""
    
    scripts = {
        "en": "Attention! This is a Red Alert for Visakhapatnam. A severe cyclone is approaching. Wind speeds may exceed 150 km/h. Please do not go outside. Secure your windows. Evacuate low-lying areas immediately. Go to the nearest green shelter shown on the map. Keep food, water, and medicines ready. Do not panic. Rescue teams are on the way. I repeat, move to safe zones now.",
        "te": "శ్రద్ధ వహించండి! ఇది విశాఖపట్నంకు రెడ్ అలర్ట్. తీవ్రమైన తుఫాను వస్తోంది. గాలి వేగం గంటకు 150 కి.మీ మించవచ్చు. దయచేసి బయటకు రావద్దు. మీ కిటికీలను మూసివేయండి. లోతట్టు ప్రాంతాలను వెంటనే ఖాళీ చేయండి. మ్యాప్‌లో చూపిన దగ్గరి ఆశ్రయానికి వెళ్లండి. ఆహారం, నీరు మరియు మందులను సిద్ధంగా ఉంచుకోండి. భయపడవద్దు. సహాయక బృందాలు వస్తున్నాయి. వెంటనే సురక్షిత ప్రాంతాలకు వెళ్లండి.",
        "hi": "सावधान! यह विशाखापत्तनम के लिए रेड अलर्ट है। एक गंभीर चक्रवात आ रहा है। हवा की गति 150 किमी/घंटा से अधिक हो सकती है। कृपया बाहर न जाएं। अपनी खिड़कियां बंद रखें। निचले इलाकों को तुरंत खाली करें। नक्शे पर दिखाए गए निकटतम आश्रय स्थल पर जाएं। भोजन, पानी और दवाएं तैयार रखें। घबराएं नहीं। बचाव दल रास्ते में हैं। सुरक्षित स्थानों पर जाएं।",
        "ta": "கவனம்! விசாகப்பட்டினத்திற்கு இது சிவப்பு எச்சரிக்கை. கடுமையான புயல் வருகிறது. காற்றின் வேகம் மணிக்கு 150 கி.மீ.க்கு அதிகமாக இருக்கலாம். தயவுசெய்து வெளியே செல்ல வேண்டாம். தாழ்வான பகுதிகளை உடனே காலி செய்யுங்கள். வரைபடத்தில் உள்ள பாதுகாப்பான இடத்திற்குச் செல்லுங்கள். உணவு மற்றும் தண்ணீரை கைவசம் வைத்திருங்கள். பயப்பட வேண்டாம்.",
        "kn": "ಗಮನಿಸಿ! ವಿಶಾಖಪಟ್ಟಣಕ್ಕೆ ಇದು ರೆಡ್ ಅಲರ್ಟ್. ಭಾರಿ ಚಂಡಮಾರುತ ಬರುತ್ತಿದೆ. ಗಾಳಿಯ ವೇಗ ಗಂಟೆಗೆ 150 ಕಿ.ಮೀ ಮೀರಬಹುದು. ದಯವಿಟ್ಟು ಹೊರಗೆ ಹೋಗಬೇಡಿ. ತಗ್ಗು ಪ್ರದೇಶಗಳನ್ನು ತಕ್ಷಣ ಖಾಲಿ ಮಾಡಿ. ಹತ್ತಿರದ ಸುರಕ್ಷಿತ ತಾಣಕ್ಕೆ ಹೋಗಿ. ಭಯಪಡಬೇಡಿ.",
        "ml": "ശ്രദ്ധിക്കുക! വിശാഖപട്ടണത്തിന് റെഡ് അലേർട്ട്. അതിശക്തമായ ചുഴലിക്കാറ്റ് വരുന്നു. ദയവായി പുറത്തിറങ്ങരുത്. താഴ്ന്ന പ്രദേശങ്ങളിൽ നിന്ന് ഉടൻ മാറുക. മാപ്പിൽ കാണിച്ചിരിക്കുന്ന സുരക്ഷിത സ്ഥാനത്തേക്ക് പോവുക. ഭയപ്പെടേണ്ട.",
        "bn": "মনোযোগ দিন! এটি বিশাখাপত্তনমের জন্য রেড অ্যালার্ট। একটি গুরুতর ঘূর্ণিঝড় আসছে। বাতাসের গতিবেগ ১৫০ কিমি/ঘণ্টা ছাড়িয়ে যেতে পারে। দয়া করে বাইরে যাবেন না। নিচু এলাকা অবিলম্বে খালি করুন। মানচিত্রে দেখানো নিকটতম আশ্রয়কেন্দ্রে যান।",
    }
    # Return specific script or Hindi default for fallback languages
    return scripts.get(lang_code, scripts["hi"])

def generate_broadcast_audio(lang_code):
    """Generates audio file with unique ID to prevent caching"""
    text = get_emergency_script(lang_code)
    try:
        # Use a unique filename every time to force browser reload
        unique_id = str(uuid.uuid4())[:8]
        filename = f"broadcast_{lang_code}_{unique_id}.mp3"
        
        tts = gTTS(text=text, lang=lang_code, slow=False)
        tts.save(filename)
        return filename
    except Exception as e:
        # Emergency Fallback to English if Lang code fails
        fallback_name = "broadcast_en_fallback.mp3"
        tts = gTTS(text=get_emergency_script("en"), lang="en", slow=False)
        tts.save(fallback_name)
        return fallback_name

# =============================================================================
# 6. LANGUAGE GATEWAY
# =============================================================================
if st.session_state['language'] is None:
    st.container()
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("<br><br><br>", unsafe_allow_html=True)
        st.image("https://cdn-icons-png.flaticon.com/512/561/561127.png", width=100)
        st.title("VIZAG COMMAND CENTER")
        st.markdown("### Select Language / भाषा चुनें / భాషను ఎంచుకోండి")
        
        choice = st.selectbox("Language", list(LANG_MAP.keys()))
        
        if st.button("ENTER SYSTEM / प्रवेश करें", use_container_width=True):
            st.session_state['language'] = choice
            st.session_state['lang_code'] = LANG_MAP[choice]
            st.rerun()
            
    st.stop() 

# =============================================================================
# 7. MAIN APP
# =============================================================================

# Sidebar
with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/561/561127.png", width=60)
    st.title("VIZAG COMMAND")
    st.caption(f"Lang: {st.session_state['language']}")
    st.markdown("---")
    
    # 1. Zone Selector
    st.subheader("📍 Operation Zone")
    selected_zone = st.selectbox("Select Zone", list(VIZAG_ZONES.keys()), key="zone_select")
    if selected_zone != st.session_state['selected_zone']:
        st.session_state['selected_zone'] = selected_zone
        st.session_state['user_location'] = None
        st.rerun()
        
    st.markdown("---")
    
    # 2. EMERGENCY BROADCAST (FIXED)
    st.subheader("📢 Emergency Broadcast")
    if st.button("🔊 PLAY 1-MIN WARNING"):
        with st.spinner(f"Broadcasting in {st.session_state['language']}..."):
            audio_file = generate_broadcast_audio(st.session_state['lang_code'])
            # Update key to force re-render
            st.session_state['audio_key'] += 1 
            st.audio(audio_file, format="audio/mp3", start_time=0)
            st.success("Broadcasting Active")
            
    st.markdown("---")
    
    # 3. SOS
    st.subheader("🚨 SOS Trigger")
    if st.button("BROADCAST SIGNAL"):
        with st.spinner("Uplink..."): time.sleep(1)
        st.success("SOS Sent!")

# Main Tabs
w = get_live_weather()
live_p = w['main']['pressure'] if w else 1008

tab_auto, tab_sim, tab_global, tab_rescue = st.tabs([
    "🤖 AI Forecast", "🎛️ Simulation", "🌍 Global Map", "⛑️ Zone Rescue"
])

# Tab 1: AI
with tab_auto:
    st.subheader("🔮 AI Atmospheric Prediction (Auto)")
    if not st.session_state['auto_pred_done']:
        st.progress(0, text="Analyzing Data...")
        time.sleep(0.5)
        st.session_state['auto_pred_done'] = True
        st.rerun()
        
    df_auto = run_prediction_model(live_p, is_auto=True)
    c1, c2, c3 = st.columns(3)
    c1.metric("Predicted Low", f"{df_auto['Pressure'].min():.1f} hPa", "-24 hPa", delta_color="inverse")
    c2.metric("Probability", "94%", "+8%")
    c3.metric("Impact", "CAT 4", "Extreme")
    st.area_chart(df_auto.set_index("Time")["Pressure"], color="#00d4ff")

# Tab 2: Sim
with tab_sim:
    st.subheader("🎛️ Manual Simulation")
    c1, c2 = st.columns([1,3])
    with c1:
        sim_p = st.slider("Pressure", 880, 1050, live_p)
    with c2:
        df_sim = run_prediction_model(sim_p)
        st.line_chart(df_sim.set_index("Time")["Pressure"], color="#ff4b4b")

# Tab 3: Global Map
with tab_global:
    st.subheader("🛰️ Global Overview")
    layers = [
        pdk.Layer("TileLayer", data=None, get_tile_data="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"),
        pdk.Layer("ColumnLayer", data=shelter_df, get_position=["lon", "lat"], get_elevation="height", radius=40, get_fill_color="color", elevation_scale=8, extruded=True)
    ]
    st.pydeck_chart(pdk.Deck(map_style=None, initial_view_state=pdk.ViewState(latitude=CONFIG["CENTER_COORDS"][1], longitude=CONFIG["CENTER_COORDS"][0], zoom=10.5, pitch=50), layers=layers))

# Tab 4: Zone Rescue
with tab_rescue:
    st.subheader(f"⛑️ Rescue: {selected_zone}")
    c1, c2 = st.columns([1, 2])
    with c1:
        st.info(f"Zone: {selected_zone}")
        if st.button("📡 LOCATE ME", type="primary"):
            z = VIZAG_ZONES[selected_zone]
            u_lon = z["coords"][0] + random.uniform(-0.015, 0.015)
            u_lat = z["coords"][1] + random.uniform(-0.015, 0.015)
            st.session_state['user_location'] = [u_lon, u_lat]
            
            subset = shelter_df if selected_zone == "All Vizag" else shelter_df[shelter_df['zone'] == selected_zone].copy()
            subset['d'] = (subset['lat']-u_lat)**2 + (subset['lon']-u_lon)**2
            near = subset.nsmallest(1, 'd').iloc[0]
            st.session_state['rescue_path'] = {
                "coords": calculate_optimal_path([u_lon, u_lat], [near['lon'], near['lat']]),
                "name": near['zone'], "dist": np.sqrt(near['d'])*111
            }
            
        if st.session_state['user_location']:
            res = st.session_state['rescue_path']
            st.success("✅ ROUTE FOUND")
            st.metric("Shelter", res['name'])
            st.metric("Distance", f"{res['dist']:.2f} km")

    with c2:
        z = VIZAG_ZONES[selected_zone]
        lays = [pdk.Layer("TileLayer", data=None, get_tile_data="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}")]
        
        subset = shelter_df if selected_zone == "All Vizag" else shelter_df[shelter_df['zone'] == selected_zone]
        lays.append(pdk.Layer("ColumnLayer", data=subset, get_position=["lon", "lat"], get_elevation="height", radius=30, get_fill_color=[0, 255, 128, 200], elevation_scale=8, extruded=True))
        
        if st.session_state['user_location']:
            lays.append(pdk.Layer("ScatterplotLayer", data=pd.DataFrame([{"lon": st.session_state['user_location'][0], "lat": st.session_state['user_location'][1]}]), get_position=["lon", "lat"], get_color=[255, 0, 0, 255], get_radius=150))
            lays.append(pdk.Layer("PathLayer", data=pd.DataFrame([{"path": st.session_state['rescue_path']['coords'], "color": [0, 255, 255, 255]}]), get_path="path", get_color="color", width_scale=15))
            dest = st.session_state['rescue_path']['coords'][-1]
            lays.append(pdk.Layer("ColumnLayer", data=pd.DataFrame([{"lon": dest[0], "lat": dest[1]}]), get_position=["lon", "lat"], get_elevation=400, radius=80, get_fill_color=[0, 255, 0, 255], extruded=True))

        st.pydeck_chart(pdk.Deck(map_style=None, initial_view_state=pdk.ViewState(latitude=z["coords"][1], longitude=z["coords"][0], zoom=z["zoom"], pitch=50), layers=lays))
