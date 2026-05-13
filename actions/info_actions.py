"""
actions/info_actions.py — Heure, date, calcul, salutations, aide
"""
import math, random
from datetime import datetime
from typing import Dict
from utils.logger import get_logger
logger = get_logger(__name__)

HELP = """🤖 Ce que Pépito sait faire :

▸ Ouvrir des apps  →  « ouvre Chrome », « lance Spotify »
▸ Chercher sur le web  →  « cherche Python », « c'est quoi le machine learning »
▸ Ouvrir un site  →  « ouvre youtube.com »
▸ Météo  →  « météo Paris », « quel temps à Lyon »
▸ Dossiers  →  « ouvre mes téléchargements », « affiche Documents »
▸ Notes  →  « note : rappelle-moi d'appeler Paul »
▸ Volume  →  « monte le son », « coupe le son »
▸ Système  →  « verrouille », « éteins le PC », « capture d'écran »
▸ Media  →  « pause », « chanson suivante »
▸ Calcul  →  « calcule 12 × 8 + 3 »
▸ Heure / Date  →  « quelle heure est-il ? »
▸ IP  →  « quelle est mon IP »
▸ Réveil  →  « Pépito dis-moi ! »
▸ Silence  →  « Pépito attends »"""

GREETINGS = [
    "Bonjour ! Comment puis-je t'aider aujourd'hui ?",
    "Salut ! Je suis là, qu'est-ce que je peux faire pour toi ?",
    "Hey ! Prêt à t'aider, dis-moi tout !",
]
THANKS_RESP = [
    "Avec plaisir ! 😊",
    "De rien, c'est fait pour ça !",
    "Pas de souci ! Autre chose ?",
]
BYE_RESP = [
    "Au revoir ! Je reste dans le tray si tu as besoin 👋",
    "À bientôt ! Je serai là 😊",
]


class InfoActions:
    def get_time(self, e: Dict, raw: str) -> str:
        return f"🕐 Il est {datetime.now():%H:%M:%S}."

    def get_date(self, e: Dict, raw: str) -> str:
        n = datetime.now()
        days = ["lundi","mardi","mercredi","jeudi","vendredi","samedi","dimanche"]
        months = ["janvier","février","mars","avril","mai","juin",
                  "juillet","août","septembre","octobre","novembre","décembre"]
        return f"📅 {days[n.weekday()]} {n.day} {months[n.month-1]} {n.year}."

    def calculate(self, e: Dict, raw: str) -> str:
        expr = e.get("expression", "").strip()
        if not expr:
            return "Quelle expression ?"
        clean = self._clean_expr(expr)
        try:
            ns = {k: v for k, v in math.__dict__.items() if not k.startswith("_")}
            ns.update({"abs": abs, "round": round})
            result = eval(clean, {"__builtins__": {}}, ns)
            if isinstance(result, float) and result == int(result):
                result = int(result)
            elif isinstance(result, float):
                result = round(result, 8)
            return f"🔢 {expr} = **{result}**"
        except ZeroDivisionError:
            return "❌ Division par zéro impossible."
        except Exception:
            return f"❌ Je ne sais pas calculer ça : « {expr} »"

    def _clean_expr(self, s: str) -> str:
        import re
        reps = {
            "plus": "+", "moins": "-", "fois": "*", "multiplié par": "*",
            "divisé par": "/", "modulo": "%", "puissance": "**",
            "au carré": "**2", "au cube": "**3",
            "racine de": "sqrt", "racine carrée de": "sqrt(",
            "×": "*", "÷": "/", "²": "**2", "³": "**3", "^": "**",
        }
        for k, v in reps.items():
            s = s.replace(k, v)
        s = re.sub(r"[^0-9\+\-\*\/\(\)\.\,\%\s\^a-zA-Z_]", "", s)
        return s.replace(",", ".").strip()

    def greeting(self, e: Dict, raw: str) -> str:
        n = datetime.now().hour
        period = "matin" if n < 12 else "après-midi" if n < 18 else "soir"
        return random.choice(GREETINGS) + f" Bon {period} !"

    def thanks(self, e: Dict, raw: str) -> str:
        return random.choice(THANKS_RESP)

    def goodbye(self, e: Dict, raw: str) -> str:
        return random.choice(BYE_RESP)

    def help_text(self, e: Dict, raw: str) -> str:
        return HELP
