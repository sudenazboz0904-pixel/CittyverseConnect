import os, json, csv, io, requests
import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv
from groq import Groq
from matcher import RecruitmentMatcher  # NIEUW: import matcher module

# ========= 🔑 KEYS & ENV =========
load_dotenv()
GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")
GROQ_API_KEY   = os.getenv("GROQ_API_KEY")
SHEET_URL=https://docs.google.com/spreadsheets/d/1aB2c3D4EfGhIJkLMn0pQRsTuVWXYZ1234567890/edit#gid=0

# ========= ⚙️ PAGINA INSTELLING =========
st.set_page_config(page_title="Cityverse Connect - Recruitment Edition", layout="wide")

# NIEUW: Initialiseer de matcher
if "matcher" not in st.session_state:
    st.session_state.matcher = RecruitmentMatcher()

# NIEUW: Session ID voor AVG tracking
if "session_id" not in st.session_state:
    st.session_state.session_id = os.urandom(16).hex()

# --- ruimte voor sticky top-bar ---
st.markdown("""
<style>
[data-testid="stAppViewContainer"] .main .block-container { padding-top: 4.5rem !important; }
</style>
""", unsafe_allow_html=True)

# === 🌓 Theme state + creativiteit ===
if "theme" not in st.session_state: st.session_state["theme"] = "light"
if "temp" not in st.session_state: st.session_state["temp"] = 0.40

# NIEUW: AVG consent state
if "avg_consent" not in st.session_state: st.session_state["avg_consent"] = False

with st.sidebar:
    current_icon = "☀️" if st.session_state["theme"] == "light" else "🌙"
    st.markdown(f"### {current_icon} Instellingen")

    # Theme toggle
    label = "🌙 Donker thema" if st.session_state["theme"] == "light" else "☀️ Licht thema"
    toggle = st.toggle(label, value=(st.session_state["theme"] == "dark"),
                       help="Schakel donker/licht thema voor de hele app.")
    st.session_state["theme"] = "dark" if toggle else "light"

    # NIEUW: AVG sectie
    st.divider()
    st.markdown("### 🔒 Privacy & AVG")

    if st.session_state.avg_consent:
        st.success("✅ AVG toestemming gegeven")
        if st.button("🗑️ Verwijder al mijn gegevens"):
            msg = st.session_state.matcher.revoke_consent(st.session_state.session_id)
            st.session_state.avg_consent = False
            st.success(msg)
            st.rerun()
    else:
        st.warning("⚠️ Geen AVG toestemming")

    # NIEUW: Gebruikersprofiel tonen
    if st.session_state.avg_consent and st.session_state.session_id in st.session_state.matcher.user_profiles:
        profile = st.session_state.matcher.user_profiles[st.session_state.session_id]["preferences"]
        if profile:
            st.divider()
            st.markdown("### 👤 Jouw Profiel")
            for key, value in profile.items():
                if value:
                    if isinstance(value, list):
                        st.write(f"**{key}:** {', '.join(value)}")
                    else:
                        st.write(f"**{key}:** {value}")


# ========= 🎨 THEMA CSS =========
def inject_theme(theme: str):
    if theme == "dark":
        css = """
        <style>
        :root {--bg:#0f172a;--panel:#1f2937;--text:#e5e7eb;--muted:#cbd5e1;--border:#334155;--primary:#93c5fd;}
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


# ========= 🧭 STICKY TOP-BAR =========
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


render_topbar("Cityverse Navigator", "Ontdek bedrijven & vind je perfecte match 🎯")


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
        row["stage"] = str(row.get("stage", "")).lower() in ("true", "1", "ja", "yes", "y")
        data.append(row)
    return data


def apply_filters(items, sectors=None, only_stage=None, keywords=""):
    sectors = sectors or []
    kw = keywords.lower().strip()

    def match(b):
        if sectors and b.get("sector") not in sectors: return False
        if only_stage and not b.get("stage"): return False
        if kw and kw not in f"{b.get('naam', '')} {b.get('tags', '')} {b.get('sector', '')}".lower(): return False
        return True

    return [b for b in items if match(b)]


DATA = load_sheet_csv(SHEET_CSV_URL)
ALLE_SECTOREN = sorted({b["sector"] for b in DATA})

# NIEUW: Maak embeddings voor matching
if "embeddings_created" not in st.session_state:
    st.session_state.matcher.create_bedrijf_embeddings(DATA)
    st.session_state.embeddings_created = True

# ========= THEME KLEUREN VOOR KAART =========
THEME = st.session_state["theme"]
THEME_COLORS = {
    "light": {"bg": "#ffffff", "panel": "#f8fafc", "text": "#0f172a", "border": "#e5e7eb"},
    "dark": {"bg": "#0f172a", "panel": "#1f2937", "text": "#e5e7eb", "border": "#334155"},
}[THEME]

# ========= 🧩 LAYOUT =========
col_map, col_chat = st.columns([2, 1])

# ---- 🗺️ KAART ----
with col_map:
    st.subheader("🗺️ Bedrijven & Stageplekken in Rotterdam")

    # NIEUW: Toon matches op de kaart
    show_matches = st.checkbox("🎯 Toon alleen mijn matches", value=False)

    if show_matches and st.session_state.avg_consent:
        # Haal matches op
        matches = st.session_state.matcher.find_matches(st.session_state.session_id)
        if matches:
            # Filter data voor alleen matches
            match_names = [m["bedrijf"]["naam"] for m in matches]
            gefilterd = [b for b in DATA if b["naam"] in match_names]
            st.success(f"🎯 {len(gefilterd)} matches gevonden!")
        else:
            gefilterd = DATA
            st.info("Nog geen matches - chat eerst met de bot!")
    else:
        # Normale filters
        sect_select = st.multiselect("Sectoren", ALLE_SECTOREN, default=ALLE_SECTOREN[:3])
        only_stage = st.checkbox("Alleen stages", value=False)
        zoek = st.text_input("Zoekwoord (naam, tags, sector)")
        gefilterd = apply_filters(DATA, sectors=sect_select, only_stage=only_stage, keywords=zoek)

    if not GOOGLE_MAPS_API_KEY or "VUL_HIER" in GOOGLE_MAPS_API_KEY:
        st.error("⚠️ Vul je Google Maps API-key in bovenaan dit bestand.")
    else:
        markers_json = json.dumps(gefilterd, ensure_ascii=False)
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
    st.markdown("### 🤖 Cityverse Recruitment Bot")

    colors = {
        "light": {"bg": "#ffffff", "text": "#111827", "user": "#f3f4f6", "border": "#e5e7eb"},
        "dark": {"bg": "#0f172a", "text": "#e5e7eb", "user": "#1f2937", "border": "#334155"},
    }[THEME]

    if "chat" not in st.session_state:
        # NIEUW: Start met AVG bericht
        st.session_state.chat = [
            {"role": "assistant", "content": """Welkom bij Cityverse Recruitment! 🎯

Voor ik je kan helpen met het vinden van de perfecte match, moet ik je eerst informeren over je privacy:

🔒 **AVG/GDPR Informatie:**
- Ik verzamel alleen info die nodig is voor matching
- Je gegevens worden veilig en anoniem opgeslagen  
- Geen deling met derden zonder toestemming
- Je kunt altijd je gegevens laten verwijderen
- Maximale bewaartermijn: 6 maanden

**Ga je akkoord?** (typ 'ja' of 'nee')"""}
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
        col1, col2 = st.columns([3, 1])
        with col1:
            temp = st.slider("Creativiteit", 0.0, 1.0, float(st.session_state["temp"]), 0.05)
        with col2:
            # NIEUW: Match knop
            find_matches = st.form_submit_button("🎯 Vind Matches")
        send = st.form_submit_button("💬 Verstuur")

    # NIEUW: Handle match button
    if find_matches and st.session_state.avg_consent:
        matches = st.session_state.matcher.find_matches(st.session_state.session_id)
        if matches:
            match_response = st.session_state.matcher.format_matches_for_chat(matches)
            st.session_state.chat.append({"role": "assistant", "content": match_response})
            st.rerun()

    if send:
        st.session_state["temp"] = temp
        if user_msg:
            st.session_state.chat.append({"role": "user", "content": user_msg})

            # NIEUW: Check AVG consent
            if not st.session_state.avg_consent:
                if user_msg.lower() in ["ja", "yes", "akkoord", "ok"]:
                    st.session_state.matcher.give_consent(st.session_state.session_id)
                    st.session_state.avg_consent = True
                    reply = """Bedankt voor je toestemming! 🎉

Laten we beginnen! Ik help je graag met het vinden van de perfecte baan of stage.

**Vertel me eens:**
- Wat voor werk zoek je?
- In welke sector heb je interesse?
- Zoek je een baan of stage?
- Wat zijn je belangrijkste vaardigheden?

Hoe meer je vertelt, hoe beter ik kan matchen! 💪"""
                elif user_msg.lower() in ["nee", "no", "niet akkoord"]:
                    reply = "Ik begrijp het. Zonder toestemming kan ik helaas geen gepersonaliseerde matches maken. Je kunt wel nog steeds de kaart gebruiken om bedrijven te verkennen!"
                else:
                    reply = "Voordat we verder gaan, heb ik je toestemming nodig voor het verwerken van je gegevens volgens de AVG. Typ 'ja' als je akkoord gaat, of 'nee' als je dit niet wilt."
            else:
                # NIEUW: Extract preferences uit het bericht
                try:
                    client = Groq(api_key=GROQ_API_KEY)
                    preferences = st.session_state.matcher.extract_preferences_from_chat(
                        user_msg, client, "llama-3.1-8b-instant"
                    )

                    # Update profiel
                    if preferences:
                        st.session_state.matcher.update_user_profile(
                            st.session_state.session_id, preferences
                        )

                    # Genereer een slimme response
                    system_prompt = f"""Je bent een vriendelijke recruitment assistent voor Cityverse.

Gebruikersprofiel: {json.dumps(st.session_state.matcher.user_profiles.get(st.session_state.session_id, {}).get('preferences', {}), ensure_ascii=False)}

Help de gebruiker bij het vinden van passende bedrijven/stages. Stel relevante vragen om het profiel te verbeteren.
Wees conversationeel en enthousiast. Als je genoeg info hebt, suggereer dan om matches te zoeken met de 'Vind Matches' knop."""

                    completion = client.chat.completions.create(
                        model="llama-3.1-8b-instant",
                        temperature=float(st.session_state["temp"]),
                        messages=[
                                     {"role": "system", "content": system_prompt}
                                 ] + st.session_state.chat[-5:]  # Laatste 5 berichten voor context
                    )
                    reply = completion.choices[0].message.content

                except Exception as e:
                    reply = f"⚠️ Er ging iets mis: {str(e)}"

            st.session_state.chat.append({"role": "assistant", "content": reply})
        st.rerun()