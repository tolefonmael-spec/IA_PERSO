"""
actions/fallback_action.py

Fallback intelligent avec 3 niveaux :
  1. Ollama (IA locale, gratuite, offline) — si installé et actif
  2. Réponses locales enrichies — si Ollama absent
  3. Réponses basiques — dernier recours

Ollama : https://ollama.com — installe-le et lance "ollama run mistral"
"""

import re
import random
import threading
from typing import Dict
from utils.logger import get_logger

logger = get_logger(__name__)

# ── Réponses locales enrichies ─────────────────────────────────────────────
LOCAL_RESPONSES = {
    "identite": [
        "Je suis Pépito, ton assistant IA personnel. Je tourne entièrement sur ton PC, sans cloud ni abonnement.",
        "Pépito à ton service ! Je peux ouvrir tes apps, chercher sur le web, contrôler ton PC, et discuter avec toi.",
    ],
    "capacites": [
        "Je peux : ouvrir des applications, chercher sur Google, ouvrir des dossiers, "
        "contrôler le volume, faire des captures d'écran, calculer, te donner l'heure et la date, "
        "contrôler la musique... et discuter de tout si Ollama est installé. Tape 'aide' pour la liste complète.",
    ],
    "comment_allez": [
        "Très bien, prêt à t'aider ! Quelle est ta commande ?",
        "En pleine forme ! Dis-moi ce que tu veux faire.",
        "Impeccable ! À ton service.",
    ],
    "blague": [
        "Pourquoi les plongeurs plongent-ils toujours en arrière ? Parce que sinon ils tomberaient dans le bateau !",
        "Un homme entre dans une bibliothèque : « Vous avez des livres sur la paranoïa ? » "
        "La bibliothécaire chuchote : « Ils sont juste derrière vous… »",
        "Qu'est-ce qu'un canif ? Un petit fien !",
        "Pourquoi Batman ne mange jamais ? Parce que Robin mange tout !",
        "C'est l'histoire d'un homme qui entre dans un bar... Aïe.",
    ],
    "meteo_no_city": [
        "Pour la météo, dis-moi ta ville ! Par exemple : 'météo Paris'.",
    ],
    "ollama_absent": [
        "Pour répondre à des questions générales, j'ai besoin d'Ollama.\n"
        "Installe-le gratuitement sur https://ollama.com\n"
        "Puis lance dans un terminal : ollama run mistral\n"
        "Après ça, je pourrai discuter de tout avec toi !",
    ],
    "default": [
        "Je n'ai pas compris. Tape 'aide' pour voir mes commandes, "
        "ou installe Ollama pour me rendre vraiment intelligent.",
        "Commande non reconnue. Essaie : 'ouvre Chrome', 'cherche Python sur Google', 'quelle heure est-il ?'",
    ]
}

IDENTITY_WORDS = [r"qui\s+es[- ]tu", r"ton\s+nom", r"présente[- ]toi",
                  r"c'est\s+quoi\s+ton\s+nom", r"tu\s+t'appelles"]
CAPACITY_WORDS = [r"que\s+peux[- ]tu\s+faire", r"tu\s+sais\s+faire\s+quoi",
                  r"tes\s+capacités", r"tu\s+peux\s+faire\s+quoi"]
FEELING_WORDS  = [r"comment\s+(?:tu\s+vas|vas[- ]tu|ça\s+va)", r"tu\s+vas\s+bien", r"ça\s+va\s+\?"]
JOKE_WORDS     = [r"blague", r"joke", r"fais[- ]moi\s+rire", r"raconte.*blague", r"drôle"]


class FallbackAction:
    """
    Répond aux commandes non reconnues.
    Utilise Ollama si disponible, sinon réponses locales.
    """

    def __init__(self):
        self._ollama_ok = None      # None = pas encore testé
        self._ollama_model = "mistral"
        self._check_thread = threading.Thread(target=self._check_ollama, daemon=True)
        self._check_thread.start()

    def _check_ollama(self):
        """Vérifie si Ollama est installé et actif (en arrière-plan)"""
        try:
            import urllib.request
            req = urllib.request.urlopen("http://localhost:11434/api/tags", timeout=2)
            import json
            data = json.loads(req.read())
            models = [m["name"] for m in data.get("models", [])]
            if models:
                # Préférer mistral, sinon prendre le premier dispo
                for preferred in ["mistral", "llama3", "llama2", "gemma", "phi"]:
                    if any(preferred in m for m in models):
                        self._ollama_model = preferred
                        break
                else:
                    self._ollama_model = models[0].split(":")[0]
                self._ollama_ok = True
                logger.info(f"Ollama disponible — modèle : {self._ollama_model}")
            else:
                self._ollama_ok = False
                logger.info("Ollama actif mais aucun modèle installé.")
        except Exception:
            self._ollama_ok = False
            logger.info("Ollama non disponible.")

    def respond(self, entities: Dict, raw: str) -> str:
        query = (entities.get("query") or raw or "").strip()
        q_lower = query.lower()

        # ── Réponses locales prioritaires ─────────────────────────
        if any(re.search(w, q_lower) for w in IDENTITY_WORDS):
            return self._pick("identite")
        if any(re.search(w, q_lower) for w in CAPACITY_WORDS):
            return self._pick("capacites")
        if any(re.search(w, q_lower) for w in FEELING_WORDS):
            return self._pick("comment_allez")
        if any(re.search(w, q_lower) for w in JOKE_WORDS):
            return self._pick("blague")

        # ── Ollama ────────────────────────────────────────────────
        if self._ollama_ok is True:
            response = self._ask_ollama(query)
            if response:
                return response

        if self._ollama_ok is False:
            # Proposer d'installer Ollama pour les vraies questions
            if len(query) > 8 and any(c in q_lower for c in
                ["?", "comment", "pourquoi", "qu'est", "c'est quoi", "quoi",
                 "explique", "dis-moi", "parle", "kesako", "définition",
                 "c est quoi", "kesako", "raconte", "parle-moi", "infos",
                 "c'est quoi", "qu'est-ce"]):
                return self._pick("ollama_absent")

        return self._pick("default")

    def _ask_ollama(self, prompt: str) -> str:
        """Envoie une question à Ollama et retourne la réponse"""
        try:
            import urllib.request
            import json

            system = (
                "Tu es Pépito, un assistant IA personnel qui tourne sur le PC de l'utilisateur. "
                "Tu réponds en français, de façon concise et utile. "
                "Maximum 3-4 phrases sauf si on te demande plus. "
                "Tu peux aussi exécuter des commandes Windows comme ouvrir des apps, "
                "chercher sur internet, etc."
            )

            payload = json.dumps({
                "model": self._ollama_model,
                "prompt": prompt,
                "system": system,
                "stream": False,
                "options": {
                    "temperature": 0.7,
                    "num_predict": 200,
                }
            }).encode("utf-8")

            req = urllib.request.Request(
                "http://localhost:11434/api/generate",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST"
            )

            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read())
                text = data.get("response", "").strip()
                if text:
                    logger.info(f"Ollama répond ({len(text)} chars)")
                    return text

        except Exception as e:
            logger.warning(f"Erreur Ollama : {e}")
            self._ollama_ok = False

        return ""

    def _pick(self, cat: str) -> str:
        return random.choice(LOCAL_RESPONSES.get(cat, LOCAL_RESPONSES["default"]))


class PepitoWakeAction:
    def respond(self, entities: Dict, raw: str) -> str:
        return random.choice([
            "Oui, je vous écoute ! Parlez.",
            "Présent ! Quelle est votre commande ?",
            "Me voilà ! Dites-moi tout.",
            "Je suis là, parlez !",
        ])


class PepitoSleepAction:
    def respond(self, entities: Dict, raw: str) -> str:
        return random.choice([
            "D'accord, je me mets en pause.",
            "Compris, j'attends.",
            "Ok, je me tais !",
            "Bien reçu, mode veille.",
        ])
