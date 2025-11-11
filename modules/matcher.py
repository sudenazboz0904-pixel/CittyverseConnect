import json
import hashlib
from typing import Dict, List, Optional
from datetime import datetime
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity


class RecruitmentMatcher:
    """Slimme vacature matching engine met AVG compliance"""

    def __init__(self):
        # Laad een lichtgewicht embedding model
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        self.user_profiles = {}
        self.vacature_embeddings = {}
        self.consent_status = {}

    def check_consent(self, session_id: str) -> bool:
        """Check of gebruiker AVG toestemming heeft gegeven"""
        return self.consent_status.get(session_id, False)

    def give_consent(self, session_id: str):
        """Registreer AVG toestemming"""
        self.consent_status[session_id] = True
        self.user_profiles[session_id] = {
            "created_at": datetime.now().isoformat(),
            "preferences": {},
            "search_history": []
        }

    def revoke_consent(self, session_id: str):
        """Verwijder alle gebruikersdata (recht op vergetelheid)"""
        self.consent_status.pop(session_id, None)
        self.user_profiles.pop(session_id, None)
        return "✅ Al je gegevens zijn verwijderd volgens AVG richtlijnen."

    def extract_preferences_from_chat(self, message: str, groq_client, model: str = "llama-3.1-8b-instant") -> Dict:
        """Extract gebruikersvoorkeuren uit chatberichten met Groq"""
        prompt = f"""
        Analyseer dit bericht en extract sollicitatie voorkeuren.
        Geef alleen JSON terug, geen andere tekst.

        Bericht: "{message}"

        JSON formaat:
        {{
            "functie": "gewenste rol/functie",
            "sector": "voorkeurssector",
            "locatie": "gewenste werklocatie", 
            "stage": true/false,
            "vaardigheden": ["skill1", "skill2"],
            "ervaring_jaren": nummer of null,
            "werkuren": "fulltime/parttime/flexibel",
            "salaris_min": nummer of null,
            "keywords": ["zoekterm1", "zoekterm2"]
        }}

        Als informatie ontbreekt, gebruik null.
        """

        try:
            response = groq_client.chat.completions.create(
                model=model,
                temperature=0.1,
                messages=[
                    {"role": "system",
                     "content": "Je bent een expert in het analyseren van sollicitatie voorkeuren. Geef alleen valide JSON terug."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=300
            )

            # Parse JSON response
            content = response.choices[0].message.content.strip()
            # Verwijder eventuele markdown code blocks
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]

            return json.loads(content)
        except:
            # Fallback: basis keyword extraction
            keywords = []
            sectors = ["tech", "onderwijs", "zorg", "creatief", "finance", "retail", "horeca"]
            for s in sectors:
                if s in message.lower():
                    keywords.append(s)

            return {"keywords": keywords, "stage": "stage" in message.lower()}

    def update_user_profile(self, session_id: str, preferences: Dict):
        """Update gebruikersprofiel met nieuwe voorkeuren"""
        if session_id not in self.user_profiles:
            return

        profile = self.user_profiles[session_id]

        # Merge nieuwe voorkeuren
        for key, value in preferences.items():
            if value is not None and value != "":
                if key == "keywords" or key == "vaardigheden":
                    # Voeg toe aan lijst
                    existing = profile["preferences"].get(key, [])
                    if isinstance(value, list):
                        existing.extend(value)
                    else:
                        existing.append(value)
                    profile["preferences"][key] = list(set(existing))  # Uniek maken
                else:
                    profile["preferences"][key] = value

    def create_bedrijf_embeddings(self, bedrijven: List[Dict]):
        """Maak embeddings voor alle bedrijven/vacatures"""
        for bedrijf in bedrijven:
            # Combineer alle relevante tekstvelden
            text_parts = [
                f"Bedrijf: {bedrijf.get('naam', '')}",
                f"Sector: {bedrijf.get('sector', '')}",
                f"Locatie: {bedrijf.get('stad', 'Rotterdam')}",
                f"Tags: {bedrijf.get('tags', '')}",
                f"Beschrijving: {bedrijf.get('beschrijving', '')}",
                f"Stage mogelijk: {'Ja' if bedrijf.get('stage') else 'Nee'}"
            ]

            combined_text = " ".join(text_parts)

            # Genereer embedding
            embedding = self.embedding_model.encode(combined_text)
            self.vacature_embeddings[bedrijf.get('naam', '')] = {
                "embedding": embedding,
                "data": bedrijf
            }

    def find_matches(self, session_id: str, query: str = "", top_k: int = 5) -> List[Dict]:
        """Vind beste matches op basis van gebruikersprofiel en query"""
        if not self.check_consent(session_id):
            return []

        profile = self.user_profiles.get(session_id, {}).get("preferences", {})

        # Bouw zoektekst op basis van profiel + query
        search_parts = [query] if query else []

        if profile.get("functie"):
            search_parts.append(f"functie: {profile['functie']}")
        if profile.get("sector"):
            search_parts.append(f"sector: {profile['sector']}")
        if profile.get("vaardigheden"):
            search_parts.append(f"vaardigheden: {' '.join(profile['vaardigheden'])}")
        if profile.get("keywords"):
            search_parts.extend(profile['keywords'])
        if profile.get("stage"):
            search_parts.append("stage stageplek")

        search_text = " ".join(search_parts)

        if not search_text:
            return []

        # Genereer embedding voor zoekopdracht
        query_embedding = self.embedding_model.encode(search_text)

        # Bereken similarities
        matches = []
        for naam, item in self.vacature_embeddings.items():
            similarity = cosine_similarity(
                query_embedding.reshape(1, -1),
                item["embedding"].reshape(1, -1)
            )[0][0]

            # Filter op stage indien gewenst
            if profile.get("stage") and not item["data"].get("stage"):
                continue

            matches.append({
                "score": float(similarity),
                "bedrijf": item["data"],
                "match_reasons": self._get_match_reasons(item["data"], profile)
            })

        # Sorteer op score
        matches.sort(key=lambda x: x["score"], reverse=True)

        return matches[:top_k]

    def _get_match_reasons(self, bedrijf: Dict, profile: Dict) -> List[str]:
        """Genereer redenen waarom dit een goede match is"""
        reasons = []

        if profile.get("sector") and bedrijf.get("sector") == profile["sector"]:
            reasons.append(f"✓ Sector: {profile['sector']}")

        if profile.get("stage") and bedrijf.get("stage"):
            reasons.append("✓ Biedt stages aan")

        if profile.get("locatie"):
            stad = bedrijf.get("stad", "Rotterdam")
            if profile["locatie"].lower() in stad.lower():
                reasons.append(f"✓ Locatie: {stad}")

        return reasons

    def format_matches_for_chat(self, matches: List[Dict]) -> str:
        """Format matches voor in de chatbot"""
        if not matches:
            return "Ik heb nog geen goede matches gevonden. Vertel me meer over wat je zoekt!"

        response = "🎯 **Hier zijn je beste matches:**\n\n"

        for i, match in enumerate(matches, 1):
            bedrijf = match["bedrijf"]
            score = match["score"]
            reasons = match["match_reasons"]

            response += f"**{i}. {bedrijf['naam']}**\n"
            response += f"📍 Sector: {bedrijf.get('sector', 'Onbekend')}\n"

            if reasons:
                response += f"✨ Match redenen: {', '.join(reasons)}\n"

            if bedrijf.get('website'):
                response += f"🔗 [Website]({bedrijf['website']})\n"

            response += f"📊 Match score: {score:.0%}\n\n"

        return response