"""
Chatbot Module
Integreert met Anthropic Claude API voor natuurlijke gesprekken en intent extractie
"""

import os
import json
import re
from typing import List, Dict, Tuple, Any, Optional
from dataclasses import dataclass

# Probeer anthropic te importeren
try:
    import anthropic

    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False
    print("⚠️ Anthropic library niet geïnstalleerd. Fallback modus actief.")


@dataclass
class ChatIntent:
    """Data class voor chat intenties"""
    sectoren: List[str]
    type: str  # stage/baan/allebei
    niveau: Optional[str]
    locatie: str
    skills: List[str]
    zoekwoorden: List[str]


class Chatbot:
    """Chatbot klasse voor conversatie en intent extractie"""

    def __init__(self):
        """Initialiseer de chatbot"""
        self.api_key = os.getenv("ANTHROPIC_API_KEY")
        self.client = None

        if ANTHROPIC_AVAILABLE and self.api_key:
            try:
                self.client = anthropic.Anthropic(api_key=self.api_key)
                print("✅ Anthropic Claude API verbonden")
            except Exception as e:
                print(f"⚠️ Kon geen verbinding maken met Claude API: {e}")
                self.client = None
        else:
            print("⚠️ Gebruik fallback chatbot (geen API key of library)")

        # System prompt voor Claude
        self.system_prompt = """
Je bent een vriendelijke en behulpzame career coach voor Rotterdam. Je helpt gebruikers 
bij het vinden van de perfecte stage of baan door hun wensen en vaardigheden te begrijpen.

BELANGRIJKE INSTRUCTIES:
1. Wees vriendelijk, enthousiast en ondersteunend
2. Stel verduidelijkende vragen als informatie ontbreekt
3. Onthoud de context van het gesprek
4. Extraheer intenties uit het gesprek voor matching

Bij elk bericht moet je:
1. Een natuurlijk, behulpzaam antwoord geven in het Nederlands
2. Intenties extraheren in JSON formaat

Het JSON formaat MOET exact deze structuur hebben:
```json
{
  "sectoren": ["sector naam 1", "sector naam 2"],
  "type": "stage" | "baan" | "allebei",
  "niveau": "MBO" | "HBO" | "WO" | null,
  "locatie": "Rotterdam" | "Rotterdam Noord" | etc,
  "skills": ["vaardigheid 1", "vaardigheid 2"],
  "zoekwoorden": ["zoekterm 1", "zoekterm 2"]
}
```

Voorbeeldsectoren die je kunt gebruiken:
- Zorg & Welzijn
- Techniek & Productie
- ICT & Media
- Economie, Marketing & Administratie
- Handel & Ondernemerschap
- Horeca, Toerisme & Recreatie
- Onderwijs & Opvoeding
- Kunst, Cultuur & Creatieve Industrie
- Logistiek & Transport
- Bouw, Infrastructuur & Vastgoed
- Landbouw, Natuur & Milieu
- Sport & Beweging
- Veiligheid & Defensie
- Energie & Duurzaamheid
- Financiële Dienstverlening
- Publieke Dienstverlening & Overheid
- Communicatie & Journalistiek

Geef altijd BEIDE delen in je antwoord:
1. Eerst een natuurlijk antwoord
2. Dan op een nieuwe regel: "INTENT_JSON:" gevolgd door de JSON
"""

    def process_message(
            self,
            message: str,
            history: List[Dict[str, str]],
            data: Dict[str, Any]
    ) -> Tuple[str, Optional[Dict]]:
        """
        Verwerk een gebruikersbericht

        Args:
            message: Het gebruikersbericht
            history: Gespreksgeschiedenis
            data: Beschikbare data (sectoren, bedrijven, etc.)

        Returns:
            Tuple van (response tekst, geëxtraheerde intent dict)
        """

        if self.client:
            return self._process_with_claude(message, history, data)
        else:
            return self._process_with_fallback(message, history, data)

    def _process_with_claude(
            self,
            message: str,
            history: List[Dict[str, str]],
            data: Dict[str, Any]
    ) -> Tuple[str, Optional[Dict]]:
        """
        Verwerk met Claude API
        """
        try:
            # Bouw messages array
            messages = []

            # Voeg history toe
            for h in history[-10:]:  # Laatste 10 berichten
                messages.append({
                    "role": h["role"] if h["role"] in ["user", "assistant"] else "user",
                    "content": h["content"]
                })

            # Voeg huidige bericht toe als het nog niet in history zit
            if not history or history[-1]["content"] != message:
                messages.append({
                    "role": "user",
                    "content": message
                })

            # Maak API call
            response = self.client.messages.create(
                model="claude-3-sonnet-20241022",  # Of een andere beschikbare versie
                max_tokens=1000,
                temperature=0.7,
                system=self.system_prompt,
                messages=messages
            )

            # Parse response
            full_response = response.content[0].text

            # Split response en JSON
            if "INTENT_JSON:" in full_response:
                parts = full_response.split("INTENT_JSON:")
                natural_response = parts[0].strip()
                json_part = parts[1].strip()

                # Parse JSON
                try:
                    # Verwijder eventuele markdown code blocks
                    json_part = re.sub(r'```json?\n?', '', json_part)
                    json_part = re.sub(r'```\n?', '', json_part)

                    intent_dict = json.loads(json_part)

                    # Valideer en clean intent
                    intent_dict = self._validate_intent(intent_dict, data)

                    return natural_response, intent_dict
                except json.JSONDecodeError:
                    # Als JSON parsing faalt, geef alleen natural response
                    return full_response, None
            else:
                # Geen intent JSON, probeer te extraheren met fallback
                intent = self._extract_intent_fallback(message, data)
                return full_response, intent

        except Exception as e:
            print(f"❌ Claude API error: {e}")
            # Fallback naar regel-gebaseerde verwerking
            return self._process_with_fallback(message, history, data)

    def _process_with_fallback(
            self,
            message: str,
            history: List[Dict[str, str]],
            data: Dict[str, Any]
    ) -> Tuple[str, Optional[Dict]]:
        """
        Fallback verwerking zonder LLM
        """

        # Extract intent met regels
        intent = self._extract_intent_fallback(message, data)

        # Genereer response op basis van intent
        response = self._generate_fallback_response(message, intent, data)

        return response, intent

    def _extract_intent_fallback(
            self,
            message: str,
            data: Dict[str, Any]
    ) -> Optional[Dict]:
        """
        Extraheer intent met regel-gebaseerde methode
        """

        message_lower = message.lower()

        intent = {
            'sectoren': [],
            'type': 'allebei',
            'niveau': None,
            'locatie': 'Rotterdam',
            'skills': [],
            'zoekwoorden': []
        }

        # Check voor sectoren
        sectoren = data.get('sectoren', [])
        for sector in sectoren:
            sector_naam = sector['naam'].lower()
            # Check voor sector trefwoorden
            if any(word in message_lower for word in sector_naam.split()):
                intent['sectoren'].append(sector['naam'])

        # Specifieke sector keywords
        sector_keywords = {
            'ICT & Media': ['ict', 'it', 'software', 'programmeur', 'developer', 'media', 'web'],
            'Zorg & Welzijn': ['zorg', 'verzorging', 'verpleging', 'welzijn', 'gezondheid'],
            'Horeca, Toerisme & Recreatie': ['horeca', 'restaurant', 'hotel', 'toerisme', 'recreatie'],
            'Techniek & Productie': ['techniek', 'technisch', 'productie', 'monteur', 'engineering'],
            'Handel & Ondernemerschap': ['handel', 'verkoop', 'sales', 'ondernemer', 'retail'],
            'Marketing': ['marketing', 'communicatie', 'reclame', 'adverteren'],
            'Onderwijs & Opvoeding': ['onderwijs', 'leraar', 'docent', 'opvoeding', 'educatie']
        }

        for sector_naam, keywords in sector_keywords.items():
            if any(kw in message_lower for kw in keywords):
                # Zoek de volledige sector naam
                for sector in sectoren:
                    if sector_naam in sector['naam']:
                        if sector['naam'] not in intent['sectoren']:
                            intent['sectoren'].append(sector['naam'])

        # Check voor type (stage/baan)
        if any(word in message_lower for word in ['stage', 'stagiair', 'afstuderen', 'meewerkstage']):
            intent['type'] = 'stage'
        elif any(word in message_lower for word in ['baan', 'werk', 'vacature', 'fulltime', 'parttime']):
            intent['type'] = 'baan'

        # Check voor niveau
        if 'mbo' in message_lower:
            intent['niveau'] = 'MBO'
        elif 'hbo' in message_lower:
            intent['niveau'] = 'HBO'
        elif any(word in message_lower for word in ['wo', 'universiteit', 'universitair', 'master']):
            intent['niveau'] = 'WO'

        # Check voor locaties in Rotterdam
        locaties = ['noord', 'zuid', 'west', 'oost', 'centrum', 'kralingen', 'charlois', 'feyenoord']
        for loc in locaties:
            if loc in message_lower:
                intent['locatie'] = f'Rotterdam {loc.capitalize()}'
                break

        # Extract skills
        skill_keywords = [
            'python', 'java', 'javascript', 'react', 'angular', 'node',
            'marketing', 'sales', 'communicatie', 'projectmanagement',
            'excel', 'powerpoint', 'photoshop', 'illustrator',
            'leadership', 'teamwork', 'analytisch', 'creatief',
            'engels', 'duits', 'spaans', 'chinees'
        ]

        for skill in skill_keywords:
            if skill in message_lower:
                intent['skills'].append(skill.capitalize())

        # Extract algemene zoekwoorden (substantieven)
        words = message_lower.split()
        zoekwoorden = []
        for word in words:
            # Filter out common words
            if len(word) > 3 and word not in ['deze', 'zijn', 'voor', 'naar', 'geen', 'meer', 'waar']:
                zoekwoorden.append(word)

        intent['zoekwoorden'] = zoekwoorden[:5]  # Max 5 zoekwoorden

        # Return None als er geen nuttige intent is
        if not any([intent['sectoren'], intent['skills'], len(intent['zoekwoorden']) > 2]):
            return None

        return intent

    def _generate_fallback_response(
            self,
            message: str,
            intent: Optional[Dict],
            data: Dict[str, Any]
    ) -> str:
        """
        Genereer een fallback response
        """

        if not intent:
            return """
Ik begrijp dat je op zoek bent naar een stage of baan in Rotterdam! 
Om je beter te kunnen helpen, kun je me meer vertellen over:

- In welke sector je wilt werken (bijv. ICT, Zorg, Horeca)
- Of je een stage of vaste baan zoekt
- Wat je opleidingsniveau is (MBO/HBO/WO)
- Welke vaardigheden je hebt

Bijvoorbeeld: "Ik zoek een HBO stage in de ICT sector" of 
"Zijn er marketing vacatures op MBO niveau?"
"""

        # Bouw response op basis van intent
        response_parts = []

        response_parts.append("Geweldig! Op basis van je vraag ga ik zoeken naar:")

        if intent['sectoren']:
            response_parts.append(f"✅ Sector(en): {', '.join(intent['sectoren'])}")

        if intent['type'] != 'allebei':
            response_parts.append(f"✅ Type: {'Stage' if intent['type'] == 'stage' else 'Baan'}")

        if intent['niveau']:
            response_parts.append(f"✅ Niveau: {intent['niveau']}")

        if intent['skills']:
            response_parts.append(f"✅ Vaardigheden: {', '.join(intent['skills'])}")

        if intent['locatie'] != 'Rotterdam':
            response_parts.append(f"✅ Locatie: {intent['locatie']}")

        response_parts.append("\nIk ga nu de beste matches voor je zoeken...")

        # Voeg tips toe
        if not intent['sectoren']:
            response_parts.append("\n💡 Tip: Geef een sector op voor betere resultaten!")

        if not intent['niveau']:
            response_parts.append("\n💡 Tip: Vermeld je opleidingsniveau (MBO/HBO/WO) voor preciezere matches!")

        return "\n".join(response_parts)

    def _validate_intent(self, intent: Dict, data: Dict[str, Any]) -> Dict:
        """
        Valideer en clean de intent
        """

        # Zorg voor alle vereiste velden
        validated = {
            'sectoren': intent.get('sectoren', []),
            'type': intent.get('type', 'allebei'),
            'niveau': intent.get('niveau'),
            'locatie': intent.get('locatie', 'Rotterdam'),
            'skills': intent.get('skills', []),
            'zoekwoorden': intent.get('zoekwoorden', [])
        }

        # Valideer type
        if validated['type'] not in ['stage', 'baan', 'allebei']:
            validated['type'] = 'allebei'

        # Valideer niveau
        if validated['niveau'] and validated['niveau'] not in ['MBO', 'HBO', 'WO']:
            validated['niveau'] = None

        # Filter sectoren op bestaande sectoren
        if validated['sectoren'] and data.get('sectoren'):
            valid_sectoren = [s['naam'] for s in data['sectoren']]
            validated['sectoren'] = [s for s in validated['sectoren'] if s in valid_sectoren]

        return validated

    def generate_conversation_summary(self, history: List[Dict[str, str]]) -> str:
        """
        Genereer een samenvatting van het gesprek
        """

        if not history:
            return "Nog geen gesprek gevoerd."

        summary_parts = ["Gesprekssamenvatting:"]

        # Tel user en assistant berichten
        user_messages = [m for m in history if m['role'] == 'user']
        assistant_messages = [m for m in history if m['role'] == 'assistant']

        summary_parts.append(f"- {len(user_messages)} vragen gesteld")
        summary_parts.append(f"- {len(assistant_messages)} antwoorden gegeven")

        # Laatste onderwerp
        if user_messages:
            last_topic = user_messages[-1]['content'][:50]
            summary_parts.append(f"- Laatste vraag: {last_topic}...")

        return "\n".join(summary_parts)
