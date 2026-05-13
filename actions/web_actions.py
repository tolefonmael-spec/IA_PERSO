"""
actions/web_actions.py
Actions web : recherche Google, ouverture d'URL, météo.
"""

import webbrowser
import urllib.parse
from typing import Dict, Any
from utils.logger import get_logger

logger = get_logger(__name__)


class WebActions:
    """Gère les actions liées au web"""

    def search(self, entities: Dict, raw: str) -> str:
        """Effectue une recherche Google"""
        query = entities.get("query", "").strip()

        if not query:
            return "Que voulez-vous rechercher ?"

        # Nettoyer la requête des mots parasites
        for filler in ["s'il te plaît", "stp", "svp", "please"]:
            query = query.replace(filler, "").strip()

        encoded = urllib.parse.quote(query)
        url = f"https://www.google.com/search?q={encoded}"

        logger.info(f"Recherche Google : '{query}'")
        webbrowser.open(url)

        return f"🔍 Recherche Google : \"{query}\""

    def open_url(self, entities: Dict, raw: str) -> str:
        """Ouvre une URL directement"""
        url = entities.get("url", "").strip()

        if not url:
            return "Quelle URL voulez-vous ouvrir ?"

        # Ajouter http:// si manquant
        if not url.startswith(("http://", "https://")):
            url = "https://" + url

        logger.info(f"Ouverture URL : {url}")
        webbrowser.open(url)

        return f"🌐 Ouverture de {url}"

    def weather(self, entities: Dict, raw: str) -> str:
        """Recherche la météo d'une ville"""
        city = entities.get("city", "").strip()

        if not city or city in ["la", "le", "de", "du", "à", "pour"]:
            # Météo générale
            webbrowser.open("https://www.google.com/search?q=météo+aujourd'hui")
            return "🌤 Ouverture de la météo."

        # Supprimer les mots parasites
        for word in ["la", "le", "à", "de", "pour", "aujourd'hui", "maintenant"]:
            city = city.replace(f" {word} ", " ").strip()
            if city.startswith(f"{word} "):
                city = city[len(word)+1:]

        encoded = urllib.parse.quote(f"météo {city}")
        url = f"https://www.google.com/search?q={encoded}"
        webbrowser.open(url)

        return f"🌤 Météo pour {city.title()} affichée."
