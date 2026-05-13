# ◈ JARVIS — Assistant IA Windows

Interface flottante intelligente pour PC Windows. Commandes vocales et textuelles, actions système, reconnaissance d'intentions, TTS, interface sci-fi animée.

---

## 📁 Structure du projet

```
jarvis/
├── main.py                    # Point d'entrée
├── requirements.txt           # Dépendances
├── install.bat                # Installation automatique (Windows)
├── launch.bat                 # Lancement sans console
├── custom_commands.json       # Commandes personnalisées (éditables)
│
├── ui/
│   ├── main_window.py         # Fenêtre flottante principale
│   ├── widgets.py             # OrbWidget animée, bulles de chat
│   └── styles.py              # Feuille de style Qt (thème dark)
│
├── core/
│   ├── assistant.py           # Orchestrateur central
│   ├── intent_engine.py       # Détection d'intentions (40+ patterns)
│   └── history.py             # Historique JSON persistant
│
├── actions/
│   ├── executor.py            # Dispatcher d'actions
│   ├── system_actions.py      # Shutdown, volume, capture, lock...
│   ├── app_actions.py         # Ouverture d'applications (50+ apps)
│   ├── web_actions.py         # Recherche, URL, météo
│   ├── file_actions.py        # Dossiers, fichiers, mémos
│   ├── info_actions.py        # Heure, date, calcul, aide
│   └── fallback_action.py     # IA fallback (Anthropic optionnel)
│
├── speech/
│   └── recognizer.py          # STT : Google (online) + Whisper (offline)
│
├── tts/
│   └── engine.py              # TTS : pyttsx3 (Windows SAPI5, offline)
│
├── utils/
│   ├── logger.py              # Logger console + fichier rotatif
│   └── custom_commands.py     # Chargeur de commandes JSON
│
└── logs/
    ├── jarvis.log             # Logs (auto-créé)
    └── history.json           # Historique (auto-créé)
```

---

## ⚙️ Installation

### Prérequis
- **Windows 10/11** (recommandé) — fonctionne aussi sur Linux/macOS partiellement
- **Python 3.10 ou supérieur** — https://python.org/downloads
  - ⚠️ Cochez "Add Python to PATH" lors de l'installation

### Installation automatique (recommandé)
Double-cliquez sur `install.bat` dans l'explorateur Windows.

### Installation manuelle

```bash
# 1. Cloner / extraire le projet
cd jarvis

# 2. Installer les dépendances
pip install PySide6 pyttsx3 SpeechRecognition Pillow anthropic

# 3. Installer PyAudio (micro)
pip install pyaudio
```

> **Si PyAudio échoue** (erreur de compilation) :
> ```bash
> pip install pipwin
> pipwin install pyaudio
> ```
> Ou téléchargez le wheel pré-compilé :
> https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio

---

## 🚀 Lancement

### Méthode 1 — Terminal
```bash
cd jarvis
python main.py
```

### Méthode 2 — Sans console (recommandé)
Double-cliquez sur `launch.bat`

### Méthode 3 — Avec IA fallback
```bash
set ANTHROPIC_API_KEY=sk-ant-xxxxx
python main.py
```

---

## 🎮 Utilisation

### Interface
La fenêtre apparaît en **haut à droite** de l'écran.  
Elle reste **toujours visible** au-dessus des autres fenêtres.  
Vous pouvez la **déplacer** en cliquant-glissant.

| Bouton | Action |
|--------|--------|
| `─` | Réduire dans la barre des tâches |
| `✕` | Réduire dans la barre système (tray) |
| `➤` | Envoyer le texte saisi |
| `🎙` | Activer/désactiver la reconnaissance vocale |
| `⏱ Historique` | Afficher les 10 dernières commandes |
| `🗑 Effacer` | Vider le chat |

### États de l'orbe
| Couleur | État |
|---------|------|
| 🔵 Bleu pulsant | Idle — prêt |
| 🟢 Vert avec ondes | Écoute vocale active |
| 🟡 Orange rotatif | Traitement en cours |
| 🟣 Violet pulsant | Réponse / TTS actif |

---

## 🗣️ Commandes disponibles

### Applications
```
ouvre Chrome
lance Spotify
démarre VS Code
ouvre la calculatrice
lance le bloc-notes
ouvre PowerPoint
```

### Recherche web
```
cherche Python sur Google
recherche BTS SIO
googler meilleur restaurant Paris
```

### Navigation web
```
ouvre youtube.com
va sur github.com
ouvre https://monsite.com
```

### Fichiers et dossiers
```
ouvre le dossier Documents
affiche mes téléchargements
ouvre mes images
montre le bureau
note : appeler Paul demain matin
```

### Système
```
éteins le PC
redémarre
verrouille l'écran
monte le son
baisse le volume
coupe le son
capture d'écran
ouvre le gestionnaire de tâches
ouvre l'explorateur
```

### Informations
```
quelle heure est-il ?
on est quel jour ?
calcule 15 * 8 + 3
aide
```

### Météo
```
météo Paris
quel temps fait-il à Lyon ?
météo aujourd'hui
```

---

## 🔧 Commandes personnalisées

Éditez `custom_commands.json` pour ajouter vos propres commandes :

```json
{
  "commands": [
    {
      "trigger": "mon projet",
      "action": "open_folder",
      "params": { "path": "C:\\Users\\VotreNom\\Projets\\MonAppli" },
      "description": "Ouvre votre projet"
    },
    {
      "trigger": "réunion",
      "action": "open_url",
      "params": { "url": "https://meet.google.com" },
      "description": "Ouvre Google Meet"
    },
    {
      "trigger": "serveur",
      "action": "run_command",
      "params": { "command": "python -m http.server 8000" },
      "description": "Lance le serveur local"
    }
  ]
}
```

Types d'actions disponibles : `open_app`, `open_url`, `open_folder`, `run_command`, `respond`

---

## 🤖 IA Fallback (optionnel)

Pour les commandes non reconnues, JARVIS peut utiliser l'API Anthropic.

1. Obtenez une clé API : https://console.anthropic.com
2. Configurez la variable d'environnement :

```bash
# Windows (temporaire, session courante)
set ANTHROPIC_API_KEY=sk-ant-xxxxx

# Windows (permanent)
setx ANTHROPIC_API_KEY "sk-ant-xxxxx"
```

3. Relancez JARVIS — la réponse IA s'active automatiquement.

---

## 🎤 Reconnaissance vocale hors ligne (Whisper)

Pour une STT sans internet, installez Whisper :

```bash
pip install openai-whisper torch
```

Puis modifiez dans `core/assistant.py` :
```python
# Remplacer
self._stt = SpeechRecognizer(engine="google")
# Par
self._stt = SpeechRecognizer(engine="whisper")
```

> ⚠️ Le modèle "base" de Whisper (~140 MB) se télécharge automatiquement au premier lancement.

---

## 🔊 Contrôle précis du volume

Pour un contrôle du volume en pourcentage :

```bash
pip install pycaw comtypes
```

Le code dans `system_actions.py` activera automatiquement le contrôle précis.

---

## 🔩 Ajouter une nouvelle action

1. Créez votre handler dans `actions/` :

```python
# actions/my_action.py
class MyActions:
    def my_handler(self, entities, raw):
        # votre logique
        return "Réponse"
```

2. Enregistrez dans `actions/executor.py` :

```python
from actions.my_action import MyActions
my = MyActions()
self._handlers["my_intent"] = my.my_handler
```

3. Ajoutez le pattern dans `core/intent_engine.py` :

```python
(r"(?:ma|mon)\s+déclencheur\s+(.+)", "my_intent", "param"),
```

---

## 🐛 Résolution des problèmes

| Problème | Solution |
|----------|----------|
| `ModuleNotFoundError: PySide6` | `pip install PySide6` |
| `ModuleNotFoundError: pyttsx3` | `pip install pyttsx3` |
| `PyAudio` échoue | Voir section Installation → PyAudio |
| Micro non détecté | Vérifiez les permissions micro Windows (Paramètres → Confidentialité → Microphone) |
| Fenêtre invisible | Elle est peut-être dans le tray — cliquez sur l'icône dans la barre système |
| TTS ne parle pas | Vérifiez que le son n'est pas coupé et que pyttsx3 est installé |

---

## 📝 Logs

Les logs sont dans `logs/jarvis.log` — utiles pour déboguer.

```bash
# Voir les logs en temps réel (PowerShell)
Get-Content logs\jarvis.log -Wait -Tail 50
```

---

## 📜 Licence
Projet personnel — libre d'utilisation et de modification.
