import os, json, csv, io, requests
import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv
from groq import Groq

# ========= 🔑 KEYS & ENV =========
load_dotenv()
GOOGLE_MAPS_API_KEY =
GROQ_API_KEY =
SHEET_CSV_URL =

# ========= ⚙️ PAGINA INSTELLING =========
st.set_page_config(page_title="Cityverse Connect", layout="wide")

# --- ruimte voor sticky top-bar ---
st.markdown("""
<style>
[data-testid="stAppViewContainer"] .main .block-container { padding-top: 4.5rem !important; }
</style>
""", unsafe_allow_html=True)

# === 🌓 Theme state + creativiteit ===
if "theme" not in st.session_state: st.session_state["theme"] = "light"
if "temp" not in st.session_state: st.session_state["temp"] = 0.40

with st.sidebar:
    current_icon = "☀️" if st.session_state["theme"] == "light" else "🌙"
    st.markdown(f"### {current_icon} Instellingen")
    label = "🌙 Donker thema" if st.session_state["theme"] == "light" else "☀️ Licht thema"
    toggle = st.toggle(label, value=(st.session_state["theme"] == "dark"),
                       help="Schakel donker/licht thema voor de hele app.")
    st.session_state["theme"] = "dark" if toggle else "light"

# ========= 🎨 THEMA CSS (versterkte selectors) =========
def inject_theme(theme: str):
    """
    Volledige thematisering incl. headings, labels, markdown, inputs,
    zodat ALLE teksten meekleuren.
    """
    if theme == "dark":
        css = """
        <style>
        :root {--bg:#0f172a;--panel:#1f2937;--text:#e5e7eb;--muted:#cbd5e1;--border:#334155;--primary:#93c5fd;}
        html, body, .stApp { background: var(--bg) !important; color: var(--text) !important; }
        .block-container { background: var(--bg) !important; color: var(--text) !important; }
        [data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stAppViewContainer"] > header { background: var(--bg) !important; }
        [data-testid="stSidebar"] { background: var(--panel) !important; color: var(--text) !important; }

        /* --- Tekst & koppen overal --- */
        .stMarkdown, .stText, [data-testid="stMarkdownContainer"], [data-testid="stSidebar"] * { color: var(--text) !important; }
        [data-testid="stMarkdownContainer"] h1,
        [data-testid="stMarkdownContainer"] h2,
        [data-testid="stMarkdownContainer"] h3,
        [data-testid="stMarkdownContainer"] h4,
        [data-testid="stMarkdownContainer"] p,
        .st-subheader, .stHeader { color: var(--text) !important; }

        /* --- Labels van widgets --- */
        label, .stRadio > label, .stCheckbox > label, .stSelectbox label, .stMultiSelect label,
        .stTextInput label, .css-16idsys, .css-10trblm { color: var(--text) !important; }

        /* --- Inputs/panels/buttons --- */
        input, textarea, select, button {
            background: var(--panel) !important; color: var(--text) !important; border-color: var(--border) !important;
        }
        .stButton>button { border: 1px solid var(--border) !important; }

        a { color: var(--primary) !important; }
        #map { border: 1px solid var(--border); }
        .block-container { padding-top: 1rem !important; }
        </style>
        """
    else:
        css = """
        <style>
        :root {--bg:#ffffff;--panel:#f8fafc;--text:#0f172a;--muted:#334155;--border:#e5e7eb;--primary:#2563eb;}
        html, body, .stApp { background: var(--bg) !important; color: var(--text) !important; }
        .block-container { background: var(--bg) !important; color: var(--text) !important; }
        [data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stAppViewContainer"] > header { background: var(--bg) !important; }
        [data-testid="stSidebar"] { background: var(--panel) !important; color: var(--text) !important; }

        .stMarkdown, .stText, [data-testid="stMarkdownContainer"], [data-testid="stSidebar"] * { color: var(--text) !important; }
        [data-testid="stMarkdownContainer"] h1,
        [data-testid="stMarkdownContainer"] h2,
        [data-testid="stMarkdownContainer"] h3,
        [data-testid="stMarkdownContainer"] h4,
        [data-testid="stMarkdownContainer"] p,
        .st-subheader, .stHeader { color: var(--text) !important; }

        label, .stRadio > label, .stCheckbox > label, .stSelectbox label, .stMultiSelect label,
        .stTextInput label, .css-16idsys, .css-10trblm { color: var(--text) !important; }

        input, textarea, select, button {
            background: var(--panel) !important; color: var(--text) !important; border-color: var(--border) !important;
        }
        .stButton>button { border: 1px solid var(--border) !important; }

        a { color: var(--primary) !important; }
        #map { border: 1px solid var(--border); }
        .block-container { padding-top: 1rem !important; }
        </style>
        """
    st.markdown(css, unsafe_allow_html=True)

inject_theme(st.session_state["theme"])

# ========= 🧭 STICKY TOP-BAR (serif) =========
def render_topbar(title="Cityverse Navigator", subtitle=None):
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Merriweather:wght@700;900&display=swap');
    .cv-topbar { position: sticky; top: 0; z-index: 9999; background: var(--bg);
                 border-bottom: 1px solid var(--border); box-shadow: 0 1px 0 rgba(0,0,0,0.03); }
    .cv-topbar-inner { max-width: 1200px; margin: 0 auto; padding: 12px 16px;
                       display: flex; align-items: center; justify-content: center; gap: 10px; }
    .cv-title { font-family: 'Merriweather', serif; font-weight: 900; letter-spacing: .2px;
                color: var(--text); margin: 0; line-height: 1.2; font-size: 1.30rem; }
    .cv-subtitle { font-family: Inter, system-ui, -apple-system, Segoe UI, Roboto, Arial, sans-serif;
                   color: var(--text); opacity: .75; margin: 0; line-height: 1.2; font-size: .95rem; }
    @media (min-width: 900px){ .cv-title { font-size: 1.45rem; } }
    </style>
    """, unsafe_allow_html=True)

    html = f"""
    <div class="cv-topbar">
      <div class="cv-topbar-inner">
        <h1 class="cv-title">© {title}</h1>
      </div>
      {f'<div class="cv-topbar-inner" style="padding-top:0;"><p class="cv-subtitle">{subtitle}</p></div>' if subtitle else ''}
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)

render_topbar("Cityverse Navigator", "Welkom in de Cityverse — ontdek bedrijven & stages")

# ========= 📊 DATA LADEN =========
@st.cache_data(ttl=300)
def load_sheet_csv(url: str):
    r = requests.get(url, timeout=20)
    r.raise_for_status()
    text = r.content.decode("utf-8", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    data = []
    for row in reader:
        if not row.get("naam"): continue
        try:
            row["lat"] = float(row.get("lat", "51.9225").replace(",", "."))
            row["lng"] = float(row.get("lng", "4.47917").replace(",", "."))
        except:
            row["lat"], row["lng"] = 51.9225, 4.47917
        row["stage"] = str(row.get("stage", "")).lower() in ("true","1","ja","yes","y")
        data.append(row)
    return data

def apply_filters(items, sectors=None, only_stage=None, keywords=""):
    sectors = sectors or []
    kw = keywords.lower().strip()
    def match(b):
        if sectors and b.get("sector") not in sectors: return False
        if only_stage and not b.get("stage"): return False
        if kw and kw not in f"{b.get('naam','')} {b.get('tags','')} {b.get('sector','')}".lower(): return False
        return True
    return [b for b in items if match(b)]

DATA = load_sheet_csv(SHEET_CSV_URL)
ALLE_SECTOREN = sorted({b["sector"] for b in DATA})

# ========= THEME KLEUREN VOOR KAART =========
THEME = st.session_state["theme"]
THEME_COLORS = {
    "light": {"bg":"#ffffff","panel":"#f8fafc","text":"#0f172a","border":"#e5e7eb"},
    "dark":  {"bg":"#0f172a","panel":"#1f2937","text":"#e5e7eb","border":"#334155"},
}[THEME]

# ========= 🧩 LAYOUT =========
col_map, col_chat = st.columns([2, 1])

# ---- 🗺️ KAART ----
with col_map:
    st.subheader("🗺️ Bedrijven & Stageplekken in Rotterdam")
    sect_select = st.multiselect("Sectoren", ALLE_SECTOREN, default=ALLE_SECTOREN[:3])
    only_stage = st.checkbox("Alleen stages", value=False)
    zoek = st.text_input("Zoekwoord (naam, tags, sector)")

    gefilterd = apply_filters(DATA, sectors=sect_select, only_stage=only_stage, keywords=zoek)

    if not GOOGLE_MAPS_API_KEY or "VUL_HIER" in GOOGLE_MAPS_API_KEY:
        st.error("⚠️ Vul je Google Maps API-key in bovenaan dit bestand.")
    else:
        markers_json = json.dumps(gefilterd, ensure_ascii=False)
        # geef JS je huidige thema-tekstkleur en panel
        map_html = """
        <div id="map" style="height:80vh;width:100%;border-radius:12px;"></div>
        <script>
          function _initMapInternal(){
            const markersData=__MARKERS__;
            const TEXT_COLOR="__TEXT__";
            const PANEL_COLOR="__PANEL__";
            const map=new google.maps.Map(document.getElementById('map'),{
              zoom:12,center:{lat:51.9225,lng:4.47917},mapTypeId:'roadmap',
              streetViewControl:false,mapTypeControl:true,fullscreenControl:true});
            const info=new google.maps.InfoWindow();
            (markersData||[]).forEach(b=>{
              const pos={lat:Number(b.lat)||51.9225,lng:Number(b.lng)||4.47917};
              const m=new google.maps.Marker({position:pos,map,title:b.naam});
              const stage=b.stage?"✅ Ja":"—";
              const site=(b.website||"#").replaceAll('"','&quot;');
              const html=`<div style="font-family:Inter,Arial;max-width:260px;color:${TEXT_COLOR};">
                <h4 style="margin:0 0 6px 0;color:${TEXT_COLOR};">${b.naam}</h4>
                <div style="color:${TEXT_COLOR};"><b>Sector:</b> ${b.sector}<br><b>Stage:</b> ${stage}</div>
                <a style="color:${TEXT_COLOR};text-decoration:underline;" href="${site}" target="_blank">Website</a></div>`;
              m.addListener('click',()=>{info.setContent(html);info.open(map,m);});
            });
          }
          window.initMap=_initMapInternal;
        </script>
        <script src="https://maps.googleapis.com/maps/api/js?key=__API_KEY__&callback=initMap" async defer></script>
        """.replace("__API_KEY__", GOOGLE_MAPS_API_KEY) \
           .replace("__MARKERS__", markers_json) \
           .replace("__TEXT__", THEME_COLORS["text"]) \
           .replace("__PANEL__", THEME_COLORS["panel"])
        components.html(map_html, height=600)

# ---- 💬 CHAT ----
with col_chat:
    st.markdown("### 🤖 Cityverse Chatbot")

    colors = {
        "light": {"bg":"#ffffff","text":"#111827","user":"#f3f4f6","border":"#e5e7eb"},
        "dark":  {"bg":"#0f172a","text":"#e5e7eb","user":"#1f2937","border":"#334155"},
    }[THEME]

    if "chat" not in st.session_state:
        st.session_state.chat = [
            {"role":"assistant","content":"Welkom in de Cityverse 🌆 — typ bijv.: ‘toon creatieve industrie met stage’ of ‘zoek onderwijs data’."}
        ]

    bubbles = []
    for m in st.session_state.chat:
        bg = colors["user"] if m["role"] == "user" else colors["bg"]
        align = "right" if m["role"] == "user" else "left"
        bubbles.append(
            f"<div style='background:{bg};border:1px solid {colors['border']};"
            f"border-radius:10px;padding:10px;margin:6px 0;text-align:{align};"
            f"color:{colors['text']};line-height:1.5'>{m['content']}</div>"
        )

    chat_html = f"""
      <div id="cv-chatbox"
           style="background:{colors['bg']};border:1px solid {colors['border']};
                  border-radius:12px;padding:12px;height:58vh;overflow-y:auto;">
        {''.join(bubbles)}
      </div>
      <script>
        var el = document.getElementById('cv-chatbox');
        if (el) {{ el.scrollTop = el.scrollHeight; }}
      </script>
    """
    components.html(chat_html, height=420, scrolling=False)

    with st.form("chat_form", clear_on_submit=True):
        user_msg = st.text_input("Typ je bericht…")
        temp = st.slider("Creativiteit", 0.0, 1.0, float(st.session_state["temp"]), 0.05)
        send = st.form_submit_button("Verstuur")

    if send:
        st.session_state["temp"] = temp
        if user_msg:
            st.session_state.chat.append({"role": "user", "content": user_msg})
            try:
                if not GROQ_API_KEY:
                    raise RuntimeError("The api_key client option must be set either by passing api_key to the client or by setting the GROQ_API_KEY environment variable")
                client = Groq(api_key=GROQ_API_KEY)
                completion = client.chat.completions.create(
                    model="llama-3.1-8b-instant",
                    temperature=float(st.session_state["temp"]),
                    messages=st.session_state.chat
                )
                reply = completion.choices[0].message.content
            except Exception as e:
                reply = f"⚠️ AI-fout: {e}"
            st.session_state.chat.append({"role": "assistant", "content": reply})
        st.rerun()
