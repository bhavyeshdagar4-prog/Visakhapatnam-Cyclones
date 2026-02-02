"""
VIZAG COMMAND CENTER - V54.0 (MAP FIXED EDITION)
------------------------------------------------------------
ARCHITECTURE:
- Single-File Monolith (Zero Import Errors).
- FIXED: Added 'TileLayer' to force map background rendering.
- FIXED: High-Contrast Neon Visuals for visibility.

FEATURES:
1. MISSION CONTROL: Live AI Prediction Graphs.
2. SIMULATION LAB: Interactive Weather Sliders.
3. GLOBAL MAP: 3D Heatmaps & Population Hexagons.
4. RESCUE OPS: Zone-Specific Routing with High-Vis Shelters.
"""

import streamlit as st
import pydeck as pdk
import pandas as pd
import numpy as np
import random
import time
import math
import sqlite3
from datetime import datetime, timedelta

# =============================================================================
# 1. DATABASE ENGINE (INTEGRATED)
# =============================================================================
DB_FILE = "vizag_data_fixed.db"

def init_db():
    """Initializes the SQLite database locally."""
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute('CREATE TABLE IF NOT EXISTS citizens (phone TEXT UNIQUE, timestamp TEXT)')
        conn.commit()
        conn.close()
    except:
        pass

def save_citizen(phone):
    """Saves a user record to the database."""
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        dt = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        c.execute('INSERT INTO citizens (phone, timestamp) VALUES (?, ?)', (phone, dt))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        return False
    except:
        return False

def get_all_citizens():
    """Fetches all registered users."""
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute('SELECT phone FROM citizens')
        data = [row[0] for row in c.fetchall()]
        conn.close()
        return data
    except:
        return []

# Start DB
init_db()

# =============================================================================
# 2. GLOBAL CONFIGURATION
# =============================================================================
CONFIG = {
    "APP_TITLE": "Vizag Command Center",
    "TARGET_CITY": "Visakhapatnam",
    "CENTER_COORDS": [83.2185, 17.6868],
    # Using a public tile server ensures map always loads without API Key
    "MAP_TILE_SERVER": "https://basemaps.cartocdn.com/dark_all/{z}/{x}/{y}.png"
}

VIZAG_ZONES = {
    "All Vizag": {"coords": [83.2185, 17.6868], "zoom": 10.5},
    "MVP Colony": {"coords": [83.3300, 17.7300], "zoom": 13.5},
    "Gajuwaka Industrial": {"coords": [83.1600, 17.6500], "zoom": 13.0},
    "Steel Plant": {"coords": [83.1800, 17.6350], "zoom": 13.0},
    "Rushikonda IT": {"coords": [83.3600, 17.7800], "zoom": 13.5},
    "Madhurawada": {"coords": [83.3800, 17.8200], "zoom": 13.0},
    "Pendurthi": {"coords": [83.2000, 17.7600], "zoom": 13.0},
    "RK Beach": {"coords": [83.3150, 17.7100], "zoom": 14.0}, 
    "Duvvada": {"coords": [83.1600, 17.5800], "zoom": 13.0}
}

TRANSLATIONS = {
    "en": {
        "login_title": "VIZAG COMMAND CENTER", "login_prompt": "Select Language", "login_btn": "ENTER SYSTEM",
        "sb_title": "VIZAG COMMAND", "sb_logout": "⬅️ LOGOUT",
        "tab1": "🤖 AI Mission Control", "tab2": "🎛️ Simulation", "tab3": "🌍 Global Map", "tab4": "⛑️ Zone Rescue",
        "t1_title": "🔮 AI Atmospheric Prediction", "t1_live_label": "🔴 LIVE SATELLITE FEED", 
        "t1_low": "Predicted Low", "t1_prob": "Probability", "t1_imp": "Impact",
        "t1_act_t": "⚡ SYSTEM STATUS CONSOLE", "t1_stat_ok": "✅ SYSTEMS NOMINAL",
        "t2_title": "🎛️ Manual Simulation", "t2_p": "Pressure (hPa)", "t2_w": "Wind Speed (km/h)", "t2_res_p": "Simulated Min", "t2_res_r": "Risk Level",
        "t3_title": "🛰️ Global Tactical Overview", "t3_layers": "🗺️ Map Layers",
        "l_heat": "🌪️ Cyclone Heatmap", "l_path": "⚡ Cyclone Path", "l_hex": "⬡ Pop. Density", "l_traf": "🚦 Traffic Routes", "l_safe": "⭕ Safe Radius",
        "t4_title": "⛑️ Zone Rescue Operations", "t4_sel": "Select Active Zone", "t4_cap": "Shelter Capacity", "t4_occ": "Current Occupancy"
    },
    "te": {"login_title": "విశాఖ కమాండ్ సెంటర్", "login_prompt": "భాషను ఎంచుకోండి", "login_btn": "ప్రవేశించండి", "sb_title": "విశాఖ కమాండ్", "sb_logout": "లాగౌట్", "tab1": "AI మిషన్ కంట్రోల్", "tab2": "సిమ్యులేషన్", "tab3": "గ్లోబల్ మ్యాప్", "tab4": "రక్షణ చర్యలు", "t1_title": "AI వాతావరణ అంచనా", "t1_live_label": "🔴 లైవ్ శాటిలైట్ ఫీడ్", "t1_low": "అంచనా పీడనం", "t1_prob": "సంభావ్యత", "t1_imp": "ప్రభావం", "t1_act_t": "సిస్టమ్ స్థితి", "t1_stat_ok": "✅ సురక్షితం", "t2_title": "మాన్యువల్ సిమ్యులేషన్", "t2_p": "పీడనం", "t2_w": "గాలి వేగం", "t2_res_p": "పీడనం", "t2_res_r": "ప్రమాదం", "t3_title": "గ్లోబల్ ఓవర్ వ్యూ", "t3_layers": "లేయర్లు", "l_heat": "తుఫాను", "l_path": "మార్గం", "l_hex": "సాంద్రత", "l_traf": "ట్రాఫిక్", "l_safe": "సురక్షిత", "t4_title": "జోన్ రక్షణ", "t4_sel": "జోన్ ఎంచుకోండి", "t4_cap": "సామర్థ్యం", "t4_occ": "ప్రస్తుత స్థితి"},
    "hi": {"login_title": "विजाग कमांड सेंटर", "login_prompt": "भाषा चुनें", "login_btn": "प्रवेश करें", "sb_title": "विजाग कमांड", "sb_logout": "लॉग आउट", "tab1": "AI मिशन कंट्रोल", "tab2": "सिमुलेशन", "tab3": "ग्लोबल मैप", "tab4": "बचाव कार्य", "t1_title": "AI मौसम पूर्वानुमान", "t1_live_label": "🔴 लाइव सैटेलाइट फीड", "t1_low": "दबाव", "t1_prob": "संभावना", "t1_imp": "प्रभाव", "t1_act_t": "सिस्टम स्थिति", "t1_stat_ok": "✅ सामान्य", "t2_title": "मैनुअल सिमुलेशन", "t2_p": "दबाव", "t2_w": "गति", "t2_res_p": "दबाव", "t2_res_r": "जोखिम", "t3_title": "वैश्विक अवलोकन", "t3_layers": "लेयर्स", "l_heat": "हीटमैप", "l_path": "पथ", "l_hex": "घनत्व", "l_traf": "ट्रैफ़िक", "l_safe": "सुरक्षित", "t4_title": "बचाव कार्य", "t4_sel": "क्षेत्र चुनें", "t4_cap": "क्षमता", "t4_occ": "वर्तमान स्थिति"},
    "bn": {"login_title": "বিশাখাপত্তনম কমান্ড", "login_prompt": "ভাষা", "login_btn": "প্রবেশ", "sb_title": "কমান্ড সেন্টার", "sb_logout": "লগ আউট", "tab1": "AI কন্ট্রোল", "tab2": "সিমুলেশন", "tab3": "ম্যাপ", "tab4": "উদ্ধার", "t1_title": "পূর্বাভাস", "t1_live_label": "🔴 লাইভ ফিড", "t1_low": "চাপ", "t1_prob": "সম্ভাবনা", "t1_imp": "প্রভাব", "t1_act_t": "সিস্টেম অবস্থা", "t1_stat_ok": "✅ স্বাভাবিক", "t2_title": "ম্যানুয়াল", "t2_p": "চাপ", "t2_w": "গতি", "t2_res_p": "চাপ", "t2_res_r": "ঝুঁকি", "t3_title": "ওভারভিউ", "t3_layers": "লেয়ার", "l_heat": "হিটম্যাপ", "l_path": "পথ", "l_hex": "ঘনত্ব", "l_traf": "ট্রাফিক", "l_safe": "নিরাপদ", "t4_title": "উদ্ধার", "t4_sel": "জোন", "t4_cap": "ক্ষমতা", "t4_occ": "বর্তমান"},
    "ml": {"login_title": "കമാൻഡ് സെന്റർ", "login_prompt": "ഭാഷ", "login_btn": "പ്രവേശിക്കുക", "sb_title": "കമാൻഡ്", "sb_logout": "പുറത്ത്", "tab1": "AI കണ്ട്രോൾ", "tab2": "സിമുലേഷൻ", "tab3": "മാപ്പ്", "tab4": "രക്ഷാപ്രവർത്തനം", "t1_title": "പ്രവചനം", "t1_live_label": "🔴 തത്സമയം", "t1_low": "മർദ്ദം", "t1_prob": "സാധ്യത", "t1_imp": "ആഘാതം", "t1_act_t": "സിസ്റ്റം നില", "t1_stat_ok": "✅ സുരക്ഷിതം", "t2_title": "മാനുവൽ", "t2_p": "മർദ്ദം", "t2_w": "വേഗത", "t2_res_p": "മർദ്ദം", "t2_res_r": "അപകടം", "t3_title": "അവലോകനം", "t3_layers": "ലെയറുകൾ", "l_heat": "തീവ്രത", "l_path": "പാത", "l_hex": "സാന്ദ്രത", "l_traf": "ഗതാഗതം", "l_safe": "സുരക്ഷിതം", "t4_title": "രക്ഷാപ്രവർത്തനം", "t4_sel": "മേഖല", "t4_cap": "ശേഷി", "t4_occ": "നിലവിലെ"}
}

LANG_MAP = {
    "English": "en", "Telugu (తెలుగు)": "te", "Hindi (हिंदी)": "hi",
    "Bengali (বাংলা)": "bn", "Malayalam (മലയാളം)": "ml"
}

ZONE_TRANSLATIONS = {
    "en": {k: k for k in VIZAG_ZONES.keys()},
    "te": {"All Vizag": "మొత్తం విశాఖ", "MVP Colony": "MVP కాలనీ", "Gajuwaka Industrial": "గాజువాక", "Steel Plant": "స్టీల్ ప్లాంట్", "Rushikonda IT": "రుషికొండ", "Madhurawada": "మధురవాడ", "Pendurthi": "పెందుర్తి", "RK Beach": "RK బీచ్", "Duvvada": "దువ్వాడ"},
    "hi": {"All Vizag": "पूरा विजाग", "MVP Colony": "एमवीपी कॉलोनी", "Gajuwaka Industrial": "गाजुवाका", "Steel Plant": "स्टील प्लांट", "Rushikonda IT": "ऋषिकोंडा", "Madhurawada": "मधुरवाड़ा", "Pendurthi": "पेंदुर्थी", "RK Beach": "आरके बीच", "Duvvada": "दुव्वाड़ा"},
    "bn": {"All Vizag": "সমগ্র ভাইজ্যাগ", "MVP Colony": "এমভিপি কলোনি", "Gajuwaka Industrial": "গাজুওয়াকা", "Steel Plant": "স্টিল প্ল্যান্ট", "Rushikonda IT": "ঋষিকொண்டা", "Madhurawada": "মধুরওয়াদা", "Pendurthi": "পেন্দুরথি", "RK Beach": "আরকে বিচ", "Duvvada": "दुভাদা"},
    "ml": {"All Vizag": "എല്ലാ വൈസാഗ്", "MVP Colony": "എംവിപി കോളനി", "Gajuwaka Industrial": "ഗാജുവക", "Steel Plant": "സ്റ്റീൽ പ്ലാന്റ്", "Rushikonda IT": "ഋഷികൊണ്ട", "Madhurawada": "മധുരവാഡ", "Pendurthi": "പെൻഡുർത്തി", "RK Beach": "ആർകെ ബീച്ച്", "Duvvada": "ദുവ്വാഡ"}
}

st.set_page_config(page_title="Vizag Command", page_icon="🌪️", layout="wide", initial_sidebar_state="expanded")

# HACKATHON CSS STYLING
st.markdown("""
<style>
    .stApp { background-color: #050505; color: #e0e0e0; font-family: 'Roboto', sans-serif; }
    div[data-testid="metric-container"] {
        background: linear-gradient(135deg, rgba(255, 255, 255, 0.05), rgba(255, 255, 255, 0.01));
        border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 12px; padding: 20px;
    }
    .stButton button {
        background: linear-gradient(90deg, #00d2ff 0%, #3a7bd5 100%); 
        color: white; border: none; border-radius: 6px; font-weight: bold; width: 100%;
        text-transform: uppercase; letter-spacing: 1px;
    }
    div[data-testid="stExpander"] { border: 1px solid rgba(0, 255, 0, 0.3); border-radius: 10px; }
    h1, h2, h3 { color: #ffffff; }
    header {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

# =============================================================================
# 3. HELPER LOGIC
# =============================================================================

if 'app_mode' not in st.session_state: st.session_state['app_mode'] = 'login'
if 'lang_code' not in st.session_state: st.session_state['lang_code'] = "en"
if 'sim_time' not in st.session_state: st.session_state['sim_time'] = 0

def get_txt(key):
    code = st.session_state['lang_code']
    return TRANSLATIONS.get(code, TRANSLATIONS['en']).get(key, TRANSLATIONS['en'].get(key, key))

def get_safe_lon_limit(lat):
    """Calculates coastal boundary."""
    return 83.22 + 0.9 * (lat - 17.62)

@st.cache_data
def generate_zone_shelters():
    """Generates procedural shelter data."""
    shelters = []
    for name, data in VIZAG_ZONES.items():
        count = 60 if name == "All Vizag" else 40
        for i in range(count):
            if name == "All Vizag":
                lat = random.uniform(17.60, 17.80)
                lon = random.uniform(83.15, 83.35)
            else:
                lat = data["coords"][1] + random.uniform(-0.015, 0.015)
                lon = data["coords"][0] + random.uniform(-0.015, 0.015)
            
            max_safe = get_safe_lon_limit(lat)
            if lon > max_safe: lon = max_safe - (lon - max_safe)
            
            cap = random.randint(100, 600)
            
            shelters.append({
                "lon": lon, "lat": lat, "zone": name, 
                "height": cap, "capacity": cap,
                "occupancy": random.randint(0, cap),
                "label": f"SHELTER-{i+100}",
                "color": [0, 255, 128, 255] # NEON GREEN
            })
    return pd.DataFrame(shelters)

shelter_df = generate_zone_shelters()

def generate_heatmap_data(offset=0):
    data = []
    center = [83.55 - (offset * 0.005), 17.60 + (offset * 0.005)] 
    for _ in range(300):
        data.append([
            center[0] + random.gauss(0, 0.08), 
            center[1] + random.gauss(0, 0.08), 
            random.uniform(0.5, 1.0)
        ])
    return pd.DataFrame(data, columns=['lon', 'lat', 'weight'])

def generate_population_data():
    data = []
    center = CONFIG["CENTER_COORDS"]
    for _ in range(500):
        lat = center[1] + random.gauss(0, 0.06)
        lon = center[0] + random.gauss(0, 0.06)
        if lon < get_safe_lon_limit(lat): 
            data.append([lon, lat])
    return pd.DataFrame(data, columns=['lon', 'lat'])

def generate_traffic_routes():
    return [
        {"path": [[83.30, 17.68], [83.32, 17.70]], "color": [0, 255, 0, 200]},
        {"path": [[83.25, 17.70], [83.28, 17.72]], "color": [255, 0, 0, 200]},
        {"path": [[83.35, 17.75], [83.38, 17.78]], "color": [255, 255, 0, 200]}
    ]

def generate_cyclone_path(offset=0):
    shift = offset * 0.01
    return [
        [83.65 - shift, 17.40 + shift], 
        [83.60 - shift, 17.45 + shift], 
        [83.55 - shift, 17.50 + shift]
    ]

def run_prediction_model(base_p, is_auto=False):
    times, vals = [], []
    curr = base_p + random.uniform(-2, 2)
    trend = -0.8 if is_auto else -0.5
    for i in range(24): 
        times.append((datetime.now() + timedelta(hours=i)).strftime("%H:%M"))
        curr += (trend + random.uniform(-0.3, 0.3))
        if curr < 880: curr = 880
        vals.append(curr)
    return pd.DataFrame({"Time": times, "Pressure": vals})

# =============================================================================
# 4. APP UI
# =============================================================================

if st.session_state['app_mode'] == 'login':
    st.container()
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("<br><br><br>", unsafe_allow_html=True)
        st.image("https://cdn-icons-png.flaticon.com/512/561/561127.png", width=100)
        st.title(get_txt('login_title'))
        st.markdown(f"### {get_txt('login_prompt')}")
        choice = st.selectbox("Language", list(LANG_MAP.keys()), key="login_lang_selector")
        if st.button(get_txt('login_btn'), key="login_btn_enter", use_container_width=True):
            st.session_state['lang_code'] = LANG_MAP[choice]
            st.session_state['app_mode'] = 'dashboard'
            st.rerun()

else:
    with st.sidebar:
        st.image("https://cdn-icons-png.flaticon.com/512/561/561127.png", width=60)
        st.title(get_txt('sb_title'))
        st.caption(f"Lang: {st.session_state['lang_code']}")
        try:
            count = len(get_all_citizens())
            st.metric("👥 Users in DB", count)
        except:
            st.metric("👥 Users in DB", 0)
        st.markdown("---")
        if st.button(get_txt('sb_logout'), key="sidebar_logout_btn"):
            st.session_state['app_mode'] = 'login'
            st.rerun()

    live_p = 1008
    tab1, tab2, tab3, tab4 = st.tabs([get_txt('tab1'), get_txt('tab2'), get_txt('tab3'), get_txt('tab4')])

    # TAB 1: MISSION CONTROL
    with tab1:
        st.markdown(f"### {get_txt('t1_live_label')}")
        live_mode = st.toggle("STATUS: ONLINE", value=False, key="live_mode_toggle")
        
        if live_mode:
            time.sleep(1.5)
            st.session_state['sim_time'] += 1
            st.rerun()
            
        st.markdown("---")
        st.subheader(f"📊 {get_txt('t1_title')}")
        
        df_auto = run_prediction_model(live_p, is_auto=True)
        min_p = df_auto['Pressure'].min()
        
        # Calculate Logic
        prob_val = 0
        if min_p < 1000:
            prob_val = (1000 - min_p) * 0.9 
            if prob_val > 99: prob_val = 99
            
        cat_val = "CAT 1"
        if min_p < 965: cat_val = "CAT 2"
        if min_p < 945: cat_val = "CAT 3"
        if min_p < 920: cat_val = "CAT 4"
        if min_p < 900: cat_val = "CAT 5"

        c1, c2, c3 = st.columns(3)
        c1.metric(get_txt('t1_low'), f"{min_p:.1f} hPa", "-24 hPa", delta_color="inverse")
        c2.metric(get_txt('t1_prob'), f"{prob_val:.1f}%", "+8%")
        c3.metric(get_txt('t1_imp'), cat_val, "Severe")
        st.line_chart(df_auto.set_index("Time")["Pressure"], color="#00d4ff")

    # TAB 2: SIMULATION
    with tab2:
        st.subheader(get_txt('t2_title'))
        c1, c2 = st.columns([1,3])
        with c1:
            st.markdown("### Parameters")
            sim_p = st.slider(get_txt('t2_p'), 880, 1050, live_p, key="sim_p_slider")
            sim_w = st.slider(get_txt('t2_w'), 0, 250, 120, key="sim_w_slider")
        with c2:
            st.markdown("### Projected Outcome")
            df_sim = run_prediction_model(sim_p)
            st.line_chart(df_sim.set_index("Time")["Pressure"], color="#ff4b4b")
            m1, m2 = st.columns(2)
            m1.metric(get_txt('t2_res_p'), f"{df_sim['Pressure'].min():.1f} hPa")
            risk_txt = "EXTREME" if sim_w > 180 else "HIGH"
            m2.metric(get_txt('t2_res_r'), risk_txt)

    # TAB 3: GLOBAL MAP
    with tab3:
        st.subheader(get_txt('t3_title'))
        c_layers, c_map = st.columns([1, 4])
        with c_layers:
            st.markdown(f"### {get_txt('t3_layers')}")
            show_heat = st.checkbox(get_txt('l_heat'), True)
            show_path = st.checkbox(get_txt('l_path'), True)
            show_hex = st.checkbox(get_txt('l_hex'), True)
            show_traf = st.checkbox(get_txt('l_traf'), True)
            show_safe = st.checkbox(get_txt('l_safe'), True)
        
        with c_map:
            # FIX: ADDED TILE LAYER (Dark Matter) to prevent black void
            layers = [
                pdk.Layer(
                    "TileLayer",
                    data=None,
                    get_tile_data=CONFIG["MAP_TILE_SERVER"],
                )
            ]
            t_offset = st.session_state['sim_time'] % 15
            
            if show_heat:
                 layers.append(pdk.Layer("HeatmapLayer", data=generate_heatmap_data(t_offset), get_position=['lon', 'lat'], get_weight="weight", radiusPixels=40, opacity=0.6))
            if show_path:
                 layers.append(pdk.Layer("PathLayer", data=[{"path": generate_cyclone_path(t_offset), "color": [255, 165, 0]}], get_path="path", get_color="color", width_scale=20, width_min_pixels=3))
            if show_traf:
                 layers.append(pdk.Layer("PathLayer", data=generate_traffic_routes(), get_path="path", get_color="color", width_scale=20, width_min_pixels=3))
            if show_hex:
                 layers.append(pdk.Layer("HexagonLayer", data=generate_population_data(), get_position=['lon', 'lat'], radius=200, elevation_scale=4, elevation_range=[0, 1000], pickable=True, extruded=True))

            layers.append(pdk.Layer("ColumnLayer", data=shelter_df, get_position=["lon", "lat"], get_elevation="height", radius=40, get_fill_color="color", elevation_scale=8, extruded=True, pickable=True, auto_highlight=True))
            
            st.pydeck_chart(pdk.Deck(map_style=None, initial_view_state=pdk.ViewState(latitude=CONFIG["CENTER_COORDS"][1], longitude=CONFIG["CENTER_COORDS"][0], zoom=10.5, pitch=50), layers=layers))

    # TAB 4: RESCUE (FIXED VISIBILITY)
    with tab4:
        st.subheader(get_txt('t4_title'))
        
        zone_name_map = ZONE_TRANSLATIONS.get(st.session_state['lang_code'], ZONE_TRANSLATIONS['en'])
        display_to_key = {v: k for k, v in zone_name_map.items()}
        selected_display_name = st.selectbox(get_txt('t4_sel'), list(zone_name_map.values()), key="tab4_zone_select")
        selected_zone_key = display_to_key[selected_display_name]
        
        # Determine Data Subset & View
        if selected_zone_key == "All Vizag":
            zone_subset = shelter_df
            view_zoom = 10.5
            view_lat = CONFIG["CENTER_COORDS"][1]
            view_lon = CONFIG["CENTER_COORDS"][0]
        else:
            zone_subset = shelter_df[shelter_df['zone'] == selected_zone_key]
            z_data = VIZAG_ZONES[selected_zone_key]
            view_zoom = z_data["zoom"] + 1.5 # ZOOM IN CLOSER FOR ZONES
            view_lat = z_data["coords"][1]
            view_lon = z_data["coords"][0]

        col_map, col_stats = st.columns([3, 1])

        with col_map:
            rescue_layers = [
                # FIX: ADDED TILE LAYER HERE TOO
                pdk.Layer(
                    "TileLayer",
                    data=None,
                    get_tile_data=CONFIG["MAP_TILE_SERVER"],
                ),
                # 1. SHELTERS (Massive Elevation for Visibility)
                pdk.Layer(
                    "ColumnLayer", 
                    data=zone_subset, 
                    get_position=["lon", "lat"], 
                    get_elevation="height", 
                    radius=60, # Thicker pillars
                    get_fill_color=[0, 255, 128, 255], 
                    elevation_scale=15, # Taller pillars
                    extruded=True,
                    pickable=True
                ),
                # 2. NEON RINGS (To make them pop)
                pdk.Layer(
                    "ScatterplotLayer",
                    data=zone_subset,
                    get_position=["lon", "lat"],
                    get_radius=400,
                    get_fill_color=[0, 255, 255, 30],
                    stroked=True,
                    get_line_color=[0, 255, 255, 200],
                    line_width_min_pixels=3
                ),
                # 3. TEXT LABELS (To read capacity)
                pdk.Layer(
                    "TextLayer",
                    data=zone_subset,
                    get_position=["lon", "lat"],
                    get_text="label",
                    get_color=[255, 255, 255],
                    get_size=18,
                    get_angle=0,
                    get_text_anchor="middle",
                    get_alignment_baseline="center"
                )
            ]
            
            st.pydeck_chart(pdk.Deck(
                map_style=None,
                initial_view_state=pdk.ViewState(latitude=view_lat, longitude=view_lon, zoom=view_zoom, pitch=45),
                layers=rescue_layers,
                tooltip={"html": "<b>Shelter:</b> {label}<br/><b>Capacity:</b> {capacity}", "style": {"color": "white"}}
            ))

        with col_stats:
            st.markdown(f"### Zone Analytics")
            st.info(f"📍 {selected_display_name}")
            
            total_cap = zone_subset['capacity'].sum()
            total_occ = zone_subset['occupancy'].sum()
            
            st.metric(get_txt('t4_cap'), f"{total_cap} People")
            st.metric(get_txt('t4_occ'), f"{total_occ} People")
            
            perc = (total_occ / total_cap) * 100 if total_cap > 0 else 0
            st.progress(min(int(perc), 100))
            st.caption(f"{perc:.1f}% Full")
            
            st.markdown("---")
            st.write("**Active Shelters:**")
            st.dataframe(zone_subset[['label', 'capacity']], use_container_width=True, hide_index=True)