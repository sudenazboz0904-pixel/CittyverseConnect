import os, json
import streamlit as st
import streamlit.components.v1 as components
from groq import Groq

# =========================================
# 🔑 KEYS (VUL IN OF ZET IN .ENV)
# =========================================
GOOGLE_MAPS_API_KEY =
GROQ_API_KEY =
# =========================================

# ---------- APP CONFIG ----------
st.set_page_config(page_title="Cityverse Connect (Kaart + Chat)", layout="wide")

# ---------- CLIENT ----------
client = Groq(api_key=GROQ_API_KEY)

# ---------- DATA ----------
DATA_PATH = os.path.join("data", "bedrijven_rotterdam.json")
BEDRIJVEN = []
if os.path.exists(DATA_PATH):
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        BEDRIJVEN = json.load(f)
else:
    st.warning("Plaats je data in: `data/bedrijven_rotterdam.json` (zie voorbeeld dat we eerder hebben gebruikt).")

# Normaliseer velden (voorkom JS-fouten)
for b in BEDRIJVEN:
    b.setdefault("naam", "Onbekend")
    b.setdefault("sector", "Overig")
    b.setdefault("lat", 51.9225)
    b.setdefault("lng", 4.47917)
    b.setdefault("website", "#")
    b.setdefault("stage", False)

ALLE_SECTOREN = sorted({b["sector"] for b in BEDRIJVEN}) if BEDRIJVEN else []

# ---------- LAYOUT ----------
col_map, col_chat = st.columns([2, 1])

# ---------- KAART (LINKS) ----------
with col_map:
    st.subheader("🗺️ Bedrijven & Stageplekken in Rotterdam")

    c1, c2, c3 = st.columns([1.3, 1, 1])
    with c1:
        sect_select = st.multiselect("Sectoren", ALLE_SECTOREN, default=ALLE_SECTOREN[:4] if ALLE_SECTOREN else [])
    with c2:
        only_stage = st.checkbox("Alleen stages", value=False)
    with c3:
        zoek = st.text_input("Zoek (naam/website)", "")

    def match(b):
        ok1 = (not sect_select) or (b["sector"] in sect_select)
        z = (zoek or "").strip().lower()
        ok2 = (not z) or (z in b["naam"].lower() or z in b["website"].lower())
        ok3 = (not only_stage) or bool(b.get("stage"))
        return ok1 and ok2 and ok3

    gefilterd = [b for b in BEDRIJVEN if match(b)] if BEDRIJVEN else []
    markers_json = json.dumps(gefilterd, ensure_ascii=False)

    map_template = """
      <div id="map" style="height:80vh;width:100%;border-radius:12px;"></div>
      <script>
        const markersData = __MARKERS__;
        function initMap() {
          const center = { lat: 51.9225, lng: 4.47917 };
          const map = new google.maps.Map(document.getElementById('map'), {
            zoom: 12,
            center: center,
            mapTypeId: 'roadmap',
            streetViewControl: false,
            mapTypeControl: true,
            fullscreenControl: true
          });
          const info = new google.maps.InfoWindow();
          (markersData || []).forEach(b => {
            try {
              const pos = { lat: Number(b.lat) || 51.9225, lng: Number(b.lng) || 4.47917 };
              const m = new google.maps.Marker({ position: pos, map: map, title: b.naam });
              const stageBadge = b.stage ? "✅ Ja" : "—";
              const safeSite = (b.website || "#").replaceAll('"','&quot;');
              const html = `
                <div style="font-family: Inter, system-ui, Arial; max-width: 260px;">
                  <h4 style="margin:0 0 6px 0;">${b.naam}</h4>
                  <div><b>Sector:</b> ${b.sector}</div>
                  <div><b>Stage:</b> ${stageBadge}</div>
                  <div style="margin-top:6px;"><a href="${safeSite}" target="_blank" rel="noopener">Website</a></div>
                </div>`;
              m.addListener('click', () => { info.setContent(html); info.open(map, m); });
            } catch (e) {
              console.warn('Marker fout:', e);
            }
          });
        }
      </script>
      <script src="https://maps.googleapis.com/maps/api/js?key=__API_KEY__&callback=initMap" async defer></script>
    """
    map_html = map_template.replace("__MARKERS__", markers_json).replace("__API_KEY__", GOOGLE_MAPS_API_KEY)
    components.html(map_html, height=600)

# ---------- CHAT (RECHTS, VAST PANEEL + SCROLL) ----------
with col_chat:
    # Paneelstijl + bubbelstijl + leesbaar font
    st.markdown("""
    <style>
      .cv-panel {
        background: #f7f9fb;
        border-radius: 16px;
        padding: 20px 18px 12px 18px;
        box-shadow: 0 0 10px rgba(0,0,0,0.08);
        font-family: Inter, system-ui, Arial, sans-serif;
      }
      .cv-title {
        font-weight: 650; font-size: 20px; color: #24324A; text-align: center; margin-bottom: 8px;
      }
      .cv-footnote { color:#6b7280; font-size:12px; text-align:center; margin-top:4px; }
      .cv-bubble { border-radius: 12px; padding: 10px 12px; margin: 6px 0; line-height: 1.5; font-size: 15px;
                   white-space: pre-wrap; overflow-wrap: anywhere; word-break: break-word; }
      .cv-user { background: #DCF8C6; text-align: right; }
      .cv-bot  { background: #E9ECF1; text-align: left; }
    </style>
    """, unsafe_allow_html=True)

    st.markdown("<div class='cv-panel'>", unsafe_allow_html=True)
    st.markdown("<div class='cv-title'>🤖 Cityverse Navigator</div>", unsafe_allow_html=True)

    if "chat" not in st.session_state:
        st.session_state.chat = [
            {"role": "assistant",
             "content": "Welkom in de Cityverse 🌆 — jouw digitale gids door Rotterdam.\n"
                        "Probeer: *‘toon creatieve hubs met stageplekken’* of *‘waar vind ik duurzame bedrijven?’*"}
        ]

    # ---- Chat render in eigen iframe met 100% hoogte (binnen iframe) ----
    CHAT_IFRAME_HEIGHT = 560  # pas aan naar wens (bijv. 520–650)

    bubbles = []
    for m in st.session_state.chat[-150:]:
        who_class = "cv-user" if m["role"] == "user" else "cv-bot"
        bubbles.append(f"<div class='cv-bubble {who_class}'>{m['content']}</div>")

    chat_html = f"""
      <html>
        <head>
          <meta charset="utf-8" />
          <style>
            html, body, #cv-wrap {{ height: 100%; margin: 0; }}
            body {{ font-family: Inter, system-ui, Arial, sans-serif; }}
            #cv-chatbox {{ height: 100%; overflow-y: auto; padding-right: 8px; background: transparent; }}
            .cv-bubble {{ border-radius: 12px; padding: 10px 12px; margin: 6px 0; line-height: 1.5; font-size: 15px;
                          white-space: pre-wrap; overflow-wrap: anywhere; word-break: break-word; }}
            .cv-user {{ background: #DCF8C6; text-align: right; }}
            .cv-bot  {{ background: #E9ECF1; text-align: left; }}
          </style>
        </head>
        <body>
          <div id="cv-wrap">
            <div id="cv-chatbox">
              {''.join(bubbles)}
            </div>
          </div>
          <script>
            var el = document.getElementById('cv-chatbox');
            if (el) {{ el.scrollTop = el.scrollHeight; }}
          </script>
        </body>
      </html>
    """
    components.html(chat_html, height=CHAT_IFRAME_HEIGHT, scrolling=False)

    # ---- Input (form → geen page-jump) ----
    with st.form("chat_form", clear_on_submit=True):
        msg = st.text_input("Typ je bericht…")
        c1, c2 = st.columns([1, 1])
        with c1:
            temp = st.slider("Creativiteit", 0.0, 1.0, 0.4, 0.1)
        with c2:
            send = st.form_submit_button("Verstuur")

    # ---- Afhandeling ----
    if send and msg:
        st.session_state.chat.append({"role": "user", "content": msg})
        with st.spinner("AI denkt na..."):
            try:
                resp = client.chat.completions.create(
                    model="llama-3.1-8b-instant",
                    temperature=float(temp),
                    messages=st.session_state.chat
                )
                reply = resp.choices[0].message.content
            except Exception as e:
                reply = f"⚠️ Fout bij AI: {e}"
        st.session_state.chat.append({"role": "assistant", "content": reply})
        st.rerun()

    st.markdown("<div class='cv-footnote'>Cityverse • Rotterdam • Beta</div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)
