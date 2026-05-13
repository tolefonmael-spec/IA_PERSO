"""
core/intent_engine.py
Moteur d'intention — patterns larges, tolérants aux fautes.
Ordre CRITIQUE : du plus spécifique au plus général.
"""
import re
from typing import Dict, Any, List, Tuple
from utils.logger import get_logger

logger = get_logger(__name__)

# Mots parasites à supprimer des noms d'app/requêtes
APP_STOPWORDS = [
    r"\s*une?\s+",
    r"^une?\s+",
    r"\s*des?\s+",
    r"\s*la\s+",
    r"\s*le\s+",
    r"\s*les\s+",
    r"\s*s['']?il\s+(?:te|vous)\s+pla[iî]t\s*",
    r"\s*stp\s*", r"\s*svp\s*", r"\s*please\s*",
    r"\s*maintenant\s*", r"\s*tout\s+de\s+suite\s*",
    r"\s*vite\s*", r"\s*rapidement\s*",
    r"\s*pour\s+moi\s*", r"\s*merci\s*",
    r"\s*ok\s*$", r"\s*allez\s*", r"\s*allons[- ]y\s*",
]

# ──────────────────────────────────────────────────────────────────
# PATTERNS — ordre : spécifique → générique
# Format : (regex, intent_type, entity_key_ou_None, valeur_statique?)
# ──────────────────────────────────────────────────────────────────
PATTERNS: List[Tuple] = [

    # ── Wake word Pépito ──────────────────────────────────────────
    (r"p[eé]pito\s+(?:dis[- ]?moi|parle[- ]moi|réveille[- ]toi|je\s+t['']écoute|t['']es\s+là|allô|hello|activ)",
     "pepito_wake", None),
    (r"p[eé]pito\s+(?:attends?|tais[- ]toi|silence|stop|chut|pause|arrête[- ]toi)",
     "pepito_sleep", None),
    (r"p[eé]pito\s+(?:aide|help|commandes?|que\s+peux[- ]tu)",
     "help", None),

    # ── Salutations ───────────────────────────────────────────────
    (r"\b(bonjour|salut|hello|hey|coucou|yo|bonsoir|good\s*morning|hi)\b",
     "greeting", None),
    (r"\b(merci|thanks?|thx|t['e]s\s+le\s+meilleur|parfait|nickel|cool|top)\b",
     "thanks", None),
    (r"\b(au\s+revoir|bye|ciao|adieu|à\s+bientôt|bonne\s+journée|bonne\s+nuit)\b",
     "goodbye", None),

    # ── Aide ──────────────────────────────────────────────────────
    (r"\b(aide|help|secours|que\s+peux[- ]tu\s+faire|tu\s+sais\s+faire\s+quoi|capacités?|qu['']est[- ]ce\s+que\s+tu\s+sais|commandes\s+disponibles?|liste\s+(?:des\s+)?commandes?)\b",
     "help", None),

    # ── Heure & Date ─────────────────────────────────────────────
    (r"\b(heure|il\s+est\s+quelle\s+heure|quelle\s+heure|what\s+time)\b",
     "get_time", None),
    (r"\b(date|quel\s+jour|on\s+est\s+le\s+combien|aujourd['']hui|quel\s+mois|on\s+est\s+en)\b",
     "get_date", None),

    # ── Calcul ────────────────────────────────────────────────────
    (r"(?:calcule?|combien\s+(?:font?|fait?|vaut?|ça\s+fait)|résoudre?|résultat\s+de)\s+(.+)",
     "calculate", "expression"),
    (r"(\d[\d\s\+\-\*\/\^\(\)\.,%]+\d)\s*[=?]?\s*$",
     "calculate", "expression"),

    # ── Météo ─────────────────────────────────────────────────────
    (r"(?:météo|meteo|temps\s+(?:qu'il\s+fait|à|de)|quel\s+temps|va[- ]t[- ]il\s+pleuvoir|température|il\s+fait\s+(?:chaud|froid))\s*(?:à|de|pour|sur|à)?\s*(.+)?",
     "weather", "city"),

    # ── URL directe — AVANT open_app ─────────────────────────────
    (r"(?:va\s+sur|ouvre[rz]?|navigue\s+(?:vers|sur)|affiche[rz]?)\s+(https?://\S+|www\.\S+|\w+\.(?:com|fr|org|net|io|co|tv|me|app|edu|gov)\S*)",
     "open_url", "url"),
    (r"\b(https?://\S+|www\.\S+|\w+\.(?:com|fr|org|net|io)\S*)\b",
     "open_url", "url"),

    # ── Questions intelligentes → IA locale (Ollama) ─────────────
    (r"(?:c[''']est\s+quoi|qu[''']est[- ]ce\s+que?|c'est\s+quoi|kesako|définition\s+de|signification\s+de)\s+(.+)",
     "ai_question", "query"),
    (r"(?:explique[- ]moi|parle[- ]moi\s+de|dis[- ]moi\s+(?:ce\s+que\s+c[''']est|ce\s+qu[''']est)|raconte[- ]moi|infos?\s+sur|j[''']aimerais\s+savoir)\s+(.+)",
     "ai_question", "query"),
    (r"(?:comment\s+(?:fonctionne|marche|ça\s+marche)|pourquoi|qu[''']est[- ]ce\s+qui)\s+(.+)",
     "ai_question", "query"),

    # ── Recherche web ─────────────────────────────────────────────
    (r"(?:cherche[rz]?|recherche[rz]?|googl[eé][rz]?|trouve[rz]?|search|info\s+sur|renseigne[- ]moi\s+sur|c['']est\s+quoi|kesako|qu['']est[- ]ce\s+que?)\s+(.+)",
     "web_search", "query"),
    (r"(?:je\s+veux\s+savoir|j['']aimerais\s+savoir|explique[- ]moi|parle[- ]moi\s+de|infos?\s+sur|dis[- ]moi\s+(?:ce\s+que|ce\s+qu'est))\s+(.+)",
     "web_search", "query"),

    # ── Dossiers spéciaux ─────────────────────────────────────────
    (r"(?:ouvre[rz]?|affiche[rz]?|montre[rz]?|accède[rz]?\s+à|va\s+dans)\s+(?:le\s+|les?\s+|mes?\s+|mon\s+)?(?:dossier\s+)?(?:documents?|mes\s+docs?)",
     "open_folder", None, "Documents"),
    (r"(?:ouvre[rz]?|affiche[rz]?|montre[rz]?|va\s+sur)\s+(?:le\s+|mon\s+)?bureau(?:\s+windows?)?",
     "open_folder", None, "Desktop"),
    (r"(?:ouvre[rz]?|affiche[rz]?|montre[rz]?)\s+(?:mes?\s+)?téléchargements?",
     "open_folder", None, "Downloads"),
    (r"(?:ouvre[rz]?|affiche[rz]?|montre[rz]?)\s+(?:mes?\s+)?(?:images?|photos?|pictures?)",
     "open_folder", None, "Pictures"),
    (r"(?:ouvre[rz]?|affiche[rz]?|montre[rz]?)\s+(?:ma\s+|mes?\s+)?(?:musique|music|mp3s?)",
     "open_folder", None, "Music"),
    (r"(?:ouvre[rz]?|affiche[rz]?|montre[rz]?)\s+(?:mes?\s+)?(?:vidéos?|films?|movies?)",
     "open_folder", None, "Videos"),

    # ── Dossier personnalisé ──────────────────────────────────────
    (r"(?:ouvre[rz]?|affiche[rz]?|montre[rz]?|accède[rz]?\s+à)\s+(?:le\s+|la\s+)?(?:dossier|répertoire|folder)\s+(.+)",
     "open_folder", "path"),
    (r"(?:ouvre[rz]?|affiche[rz]?)\s+(?:le\s+|la\s+)?(?:fichier|file)\s+(.+)",
     "open_file", "path"),

    # ── Notes / mémos ─────────────────────────────────────────────
    (r"(?:note[rz]?|mémo|rappelle[- ]moi|n'oublie\s+pas|écris?|mémorise|sauvegarde)\s*[:\-–]?\s*(.+)",
     "create_note", "content"),

    # ── Système ───────────────────────────────────────────────────
    (r"(?:éteins?|arrête\s+(?:le\s+)?pc|shutdown|coupe\s+(?:le\s+)?(?:pc|ordi)|ferme\s+(?:tout|windows)|power\s*off|étein[ds])",
     "system_shutdown", None),
    (r"(?:redémarre[rz]?|reboot|restart|relance\s+(?:le\s+)?(?:pc|ordi|windows))",
     "system_restart", None),
    (r"(?:verrouille[rz]?|vérouille[rz]?|verouille[rz]?|lock|bloque[rz]?\s+(?:le\s+)?(?:pc|écran|session|ordi|l['']écran)?)",
     "system_lock", None),
    (r"(?:veille|hibernat|sleep|mode\s+veille|mise\s+en\s+veille)",
     "system_sleep", None),
    (r"(?:vide\s+(?:la\s+)?corbeille|empty\s+(?:the\s+)?(?:trash|recycle))",
     "empty_trash", None),

    # ── Gestionnaire / Explorateur ────────────────────────────────
    (r"(?:gestionnaire\s+(?:de\s+)?tâches?|task\s*manager|processus)",
     "open_task_manager", None),
    (r"(?:explorateur|explorer|mes\s+(?:fichiers|documents|dossiers)|poste\s+de\s+travail|ce\s+pc)",
     "open_file_explorer", None),
    (r"(?:panneau\s+(?:de\s+)?(?:contrôle|configuration)|paramètres\s+windows)",
     "open_control_panel", None),

    # ── Volume ────────────────────────────────────────────────────
    (r"(?:monte[rz]?|augmente[rz]?|hausse[rz]?|mets?\s+(?:le\s+)?son\s+(?:plus\s+)?(?:fort|haut)|plus\s+fort|volume\s+(?:up|plus\s+fort))",
     "volume_up", None),
    (r"(?:baisse[rz]?|diminue[rz]?|réduis?|mets?\s+(?:le\s+)?son\s+(?:plus\s+)?(?:bas|doux)|moins\s+fort|volume\s+(?:down|moins\s+fort))",
     "volume_down", None),
    (r"(?:coupe[rz]?\s+(?:le\s+)?son|mute|sourdine|silence|sans\s+son)",
     "volume_mute", None),

    # ── Capture d'écran ───────────────────────────────────────────
    (r"(?:capture|screenshot|copie[rz]?\s+l['']écran|prends?\s+une?\s+(?:photo|capture|screenshot)|imprime[rz]?\s+écran)",
     "screenshot", None),

    # ── Réseau ────────────────────────────────────────────────────
    (r"(?:(?:quelle\s+est\s+)?mon\s+(?:adresse\s+)?ip|adresse\s+ip|my\s+ip)",
     "get_ip", None),
    (r"(?:test[e]?\s+(?:le\s+)?(?:réseau|connexion|internet|ping)|est[- ]ce\s+que\s+j['']ai\s+internet|j['']ai\s+internet)",
     "check_internet", None),


    # ── Lecture média ─────────────────────────────────────────────
    (r"(?:pause|stop|arrête\s+la\s+(?:musique|chanson|vidéo|lecture)|coupe\s+la\s+(?:musique|chanson))",
     "media_pause", None),
    (r"(?:play|lecture|reprends?|joue|continue[rz]?\s+la\s+(?:musique|lecture))",
     "media_play", None),
    (r"(?:chanson\s+suivante?|piste\s+suivante?|next\s+(?:track|song)|suivante?\s+chanson)",
     "media_next", None),
    (r"(?:chanson\s+précédente?|piste\s+précédente?|previous\s+(?:track|song)|précédente?\s+chanson)",
     "media_prev", None),

    # ── Questions intelligentes → IA locale (Ollama) ─────────────
    (r"(?:c['']est\s+quoi|qu['']est[- ]ce\s+que?|c'est\s+quoi|kesako|définition\s+de|signification\s+de)\s+(.+)",
     "ai_question", "query"),
    (r"(?:explique[- ]moi|parle[- ]moi\s+de|dis[- ]moi\s+(?:ce\s+que\s+c['']est|ce\s+qu['']est)|raconte[- ]moi|infos?\s+sur|j['']aimerais\s+savoir)\s+(.+)",
     "ai_question", "query"),
    (r"(?:comment\s+(?:fonctionne|marche|ça\s+marche)|pourquoi|qu['']est[- ]ce\s+qui)\s+(.+)",
     "ai_question", "query"),

    # ── Questions de capacite (avant open_app) ─────────────────
    (r"(?:tu\s+peux|peux[- ]tu|est[- ]ce\s+que\s+tu\s+peux|tu\s+sais|sais[- ]tu|es[- ]tu\s+capable)\s+.+",
     "ai_fallback", "query"),
    (r"(?:comment\s+(?:faire|on\s+fait)|c['']est\s+possible\s+de|est[- ]ce\s+possible)\s+.+",
     "ai_fallback", "query"),

    # ── Applications — EN DERNIER (très générique) ───────────────
    # Exclure les URLs pour ne pas capturer "ouvre youtube.com"
    (r"(?:ouvre[rz]?|lance[rz]?|démarre[rz]?|start|open|exécute[rz]?|run|active[rz]?)\s+(?:l[''e]\s+|la\s+|les?\s+|le\s+logiciel\s+)?(?!https?://)(?!\w+\.\w{2,4}\b)(.+)",
     "open_app", "app_name"),
]


class IntentEngine:
    def detect(self, text: str) -> Dict[str, Any]:
        norm = self._normalize(text)
        logger.debug(f"Intent check: '{norm}'")

        for entry in PATTERNS:
            result = self._match(entry, norm, text)
            if result:
                return result

        return {
            "type": "ai_fallback",
            "entities": {"query": text},
            "raw": text,
            "confidence": 0.2
        }

    def _normalize(self, text: str) -> str:
        t = text.lower().strip()
        t = re.sub(r'[!?.;,]+$', '', t)
        t = t.replace("\u2019", "'").replace("\u2018", "'").replace("\u2013", "-")
        return t

    def _match(self, entry: tuple, norm: str, raw: str):
        pattern     = entry[0]
        intent_type = entry[1]
        entity_key  = entry[2] if len(entry) > 2 else None
        static_val  = entry[3] if len(entry) > 3 else None

        m = re.search(pattern, norm, re.IGNORECASE)
        if not m:
            return None

        entities = {}
        if static_val is not None:
            entities[entity_key or "value"] = static_val
        elif entity_key:
            try:
                captured = None
                for g in range(m.lastindex or 0, 0, -1):
                    if m.group(g) is not None:
                        captured = m.group(g).strip()
                        break
                if captured:
                    if entity_key == "app_name":
                        captured = self._clean_stopwords(captured)
                    entities[entity_key] = captured
            except IndexError:
                pass

        return {
            "type": intent_type,
            "entities": entities,
            "raw": raw,
            "confidence": 0.9
        }

    def _clean_stopwords(self, name: str) -> str:
        for sw in APP_STOPWORDS:
            name = re.sub(sw, " ", name, flags=re.IGNORECASE)
        return name.strip()
