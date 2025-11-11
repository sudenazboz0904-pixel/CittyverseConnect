# 🏙️ Cityverse Connect Rotterdam

Een interactieve 3D kaart applicatie van Rotterdam met AI-gedreven vacature en stage matching.

## 🎯 Functionaliteiten

- **3D Kaart**: Interactieve Mapbox visualisatie van Rotterdam met bedrijven
- **AI Chatbot**: Slimme conversatie met Claude/OpenAI voor natuurlijke matching
- **Smart Matching**: Intelligente koppeling op basis van sector, skills, niveau
- **Real-time Filtering**: Direct resultaten zien op de kaart
- **Statistieken Dashboard**: Inzichten in de arbeidsmarkt

## 📋 Vereisten

- Python 3.8 of hoger
- PyCharm Professional of Community Edition
- Mapbox account (gratis) voor 3D kaart
- Optioneel: Anthropic Claude API key voor AI chatbot

## 🚀 Installatie in PyCharm (Stap-voor-Stap)

### 1. Project Setup in PyCharm

1. **Open PyCharm**
2. Klik op **"New Project"** (of File → New Project)
3. **Project locatie**: 
   - Kies een locatie, bijvoorbeeld: `C:\Projects\CityverseConnect`
   - Project naam: `CityverseConnect`
4. **Python Interpreter**:
   - Selecteer **"New environment using Virtualenv"**
   - Base interpreter: Kies je Python installatie (3.8+)
   - Vink aan: **"Inherit global site-packages"** (optioneel)
5. Klik **"Create"**

### 2. Project Bestanden Toevoegen

1. **Kopieer alle code** uit dit antwoord naar de juiste bestanden:
   - Maak de mappenstructuur exact zoals hieronder:
   ```
   CityverseConnect/
   ├── app.py
   ├── pages/
   │   ├── 1_🏙️_Kaart.py
   │   ├── 2_💬_Chatbot.py
   │   └── 3_📊_Statistieken.py
   ├── modules/
   │   ├── map_builder.py
   │   ├── chatbot.py
   │   └── matcher.py
   ├── data/
   │   ├── sectoren.json
   │   ├── bedrijven_rotterdam.json
   │   ├── vacatures.json
   │   └── vaardigheden_esco.json
   ├── assets/
   │   └── logo.svg
   ├── requirements.txt
   └── .env.example
   ```

2. **In PyCharm**: 
   - Rechtsklik op project root → New → Directory voor elke map
   - Rechtsklik op map → New → Python File voor .py bestanden
   - Rechtsklik op map → New → File voor .json bestanden

### 3. Dependencies Installeren

1. **Open Terminal in PyCharm** (onderaan het scherm)
2. Zorg dat je virtual environment actief is (je ziet `(venv)` in de terminal)
3. Run het volgende commando:
   ```bash
   pip install -r requirements.txt
   ```

### 4. Environment Variables Configureren

1. **Kopieer** `.env.example` naar `.env`:
   ```bash
   cp .env.example .env
   ```
   Of in Windows:
   ```bash
   copy .env.example .env
   ```

2. **Edit `.env` bestand**:
   - Open `.env` in PyCharm
   - Vul je Mapbox token in (krijg gratis op https://mapbox.com)
   - Optioneel: Vul Anthropic API key in

   Voorbeeld:
   ```
   MAPBOX_TOKEN=pk.eyJ1IjoieW91cnVzZXJuYW1lIiwiYSI6ImNscXh4eHh4eDAwMDAycG5vd3h4eHh4In0.xxxxxxxxxxxxx
   ANTHROPIC_API_KEY=sk-ant-api03-xxxxxxxxxxxxxxxxx
   ```

### 5. Applicatie Starten

1. **In PyCharm Terminal**, run:
   ```bash
   streamlit run app.py
   ```

2. **Browser opent automatisch** op http://localhost:8501

3. Als de browser niet opent, open handmatig: http://localhost:8501

## 🎮 Gebruik van de Applicatie

### Navigatie

De app heeft 3 hoofdpagina's (zie sidebar links):

1. **🏙️ Kaart**: 
   - 3D visualisatie van bedrijven in Rotterdam
   - Klik op markers voor bedrijfsinfo
   - Filter op sector, type (stage/baan), niveau
   - Zie matches in het rechterpaneel

2. **💬 Chatbot**:
   - Start een gesprek over wat je zoekt
   - Bijvoorbeeld: "Ik zoek een HBO stage in de ICT"
   - De bot onthoudt context tijdens het gesprek
   - Filters worden automatisch aangepast

3. **📊 Statistieken**:
   - Overzicht van alle vacatures
   - Sector verdelingen
   - Top gevraagde skills
   - Export mogelijkheden

### Tips voor Gebruik

- **Filters**: Gebruik de sidebar filters op de kaartpagina
- **Chatbot**: Wees specifiek ("HBO stage marketing Rotterdam Zuid")
- **Popups**: Klik op bedrijfsmarkers voor details
- **Reset**: Gebruik "Reset filters" om opnieuw te beginnen

## 🔧 Troubleshooting

### Probleem: ModuleNotFoundError
**Oplossing**: Installeer dependencies opnieuw:
```bash
pip install -r requirements.txt
```

### Probleem: Kaart laadt niet
**Oplossing**: 
- Check of je Mapbox token correct is in `.env`
- Token moet beginnen met `pk.`

### Probleem: Chatbot werkt niet
**Oplossing**: 
- Zonder API key werkt fallback modus (regel-gebaseerd)
- Met API key: check of key correct is en quota beschikbaar

### Probleem: Port 8501 is bezet
**Oplossing**: Gebruik andere port:
```bash
streamlit run app.py --server.port 8502
```

## 📊 Matching Algoritme

Het matching algoritme gebruikt gewogen scoring:

- **30%** Sector match
- **20%** Type match (stage/baan)
- **15%** Niveau match (MBO/HBO/WO)
- **20%** Skills overlap
- **15%** Tekst similariteit

Score = Σ(weight × match_score) voor alle criteria

## 🤖 AI Integratie

### System Prompt Template

```json
{
  "sectoren": ["lijst van sectoren"],
  "type": "stage|baan|allebei",
  "niveau": "MBO|HBO|WO|null",
  "locatie": "Rotterdam|specifieke wijk",
  "skills": ["gevraagde vaardigheden"],
  "zoekwoorden": ["zoektermen uit gesprek"]
}
```

### Fallback Modus

Zonder API key gebruikt de app regel-gebaseerde matching:
- Keyword detection voor sectoren
- Pattern matching voor type/niveau
- Basis text matching voor skills

## 🔐 API Keys

### Mapbox Token (Verplicht voor 3D kaart)
1. Ga naar https://account.mapbox.com/
2. Maak gratis account
3. Kopieer default public token
4. Plak in `.env` file

### Anthropic Claude API (Optioneel)
1. Ga naar https://console.anthropic.com/
2. Maak account en vraag API toegang
3. Genereer API key
4. Plak in `.env` file

## 📝 Data Formaat

### bedrijven_rotterdam.json
```json
{
  "id": 1,
  "naam": "Bedrijfsnaam",
  "sector_id": 1,
  "lat": 51.9244,
  "lon": 4.4777,
  "adres": "Straat 1, Rotterdam",
  "website": "https://example.com",
  "beschrijving": "Beschrijving"
}
```

### vacatures.json
```json
{
  "id": 1,
  "bedrijf_id": 1,
  "titel": "Functietitel",
  "type": "stage|baan",
  "niveau": "MBO|HBO|WO",
  "skills": ["skill1", "skill2"],
  "url": "https://link-naar-vacature.nl",
  "samenvatting": "Korte beschrijving"
}
```

## 🚢 Deployment

Voor productie deployment:

1. **Streamlit Cloud** (gratis):
   - Push naar GitHub
   - Connect op share.streamlit.io
   - Voeg secrets toe in dashboard

2. **Docker**:
   ```dockerfile
   FROM python:3.9-slim
   WORKDIR /app
   COPY . .
   RUN pip install -r requirements.txt
   CMD streamlit run app.py
   ```

3. **Heroku/Railway/Render**:
   - Voeg `Procfile` toe:
   ```
   web: streamlit run app.py --server.port $PORT
   ```

## 📚 Bronnen

- [Streamlit Docs](https://docs.streamlit.io)
- [Pydeck Docs](https://pydeck.gl)
- [Mapbox Docs](https://docs.mapbox.com)
- [Anthropic Claude API](https://docs.anthropic.com)

## 🤝 Contributing

Verbeteringen zijn welkom! Het project is modulair opgezet voor makkelijke uitbreiding.

## 📄 License

MIT License - Vrij te gebruiken voor educatieve doeleinden

---

**Veel succes met Cityverse Connect! 🚀**