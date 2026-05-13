"""
actions/executor.py
Dispatcher central : intent_type → handler.
"""
from typing import Dict, Any
from utils.logger import get_logger
logger = get_logger(__name__)


class ActionExecutor:
    def __init__(self):
        self._handlers = {}
        self._register_all()

    def _register_all(self):
        from actions.system_actions  import SystemActions
        from actions.app_actions     import AppActions
        from actions.web_actions     import WebActions
        from actions.file_actions    import FileActions
        from actions.info_actions    import InfoActions
        from actions.media_actions   import MediaActions
        from actions.fallback_action import FallbackAction, PepitoWakeAction, PepitoSleepAction

        sys_  = SystemActions()
        app   = AppActions()
        web   = WebActions()
        file_ = FileActions()
        info  = InfoActions()
        media = MediaActions()
        fb    = FallbackAction()
        wake  = PepitoWakeAction()
        slp   = PepitoSleepAction()

        # ── Pépito wake/sleep ─────────────────────────────
        self._handlers["pepito_wake"]  = wake.respond
        self._handlers["pepito_sleep"] = slp.respond

        # ── Système ───────────────────────────────────────
        self._handlers["system_shutdown"]    = sys_.shutdown
        self._handlers["system_restart"]     = sys_.restart
        self._handlers["system_lock"]        = sys_.lock
        self._handlers["system_sleep"]       = sys_.sleep
        self._handlers["open_task_manager"]  = sys_.task_manager
        self._handlers["open_control_panel"] = sys_.control_panel
        self._handlers["open_file_explorer"] = sys_.file_explorer
        self._handlers["volume_up"]          = sys_.volume_up
        self._handlers["volume_down"]        = sys_.volume_down
        self._handlers["volume_mute"]        = sys_.volume_mute
        self._handlers["screenshot"]         = sys_.screenshot
        self._handlers["empty_trash"]        = sys_.empty_trash
        self._handlers["get_ip"]             = sys_.get_ip
        self._handlers["check_internet"]     = sys_.check_internet

        # ── Applications ──────────────────────────────────
        self._handlers["open_app"] = app.open_app

        # ── Web ───────────────────────────────────────────
        self._handlers["web_search"] = web.search
        self._handlers["open_url"]   = web.open_url
        self._handlers["weather"]    = web.weather

        # ── Fichiers ──────────────────────────────────────
        self._handlers["open_folder"] = file_.open_folder
        self._handlers["open_file"]   = file_.open_file
        self._handlers["create_note"] = file_.create_note

        # ── Info ──────────────────────────────────────────
        self._handlers["get_time"]  = info.get_time
        self._handlers["get_date"]  = info.get_date
        self._handlers["calculate"] = info.calculate
        self._handlers["greeting"]  = info.greeting
        self._handlers["thanks"]    = info.thanks
        self._handlers["goodbye"]   = info.goodbye
        self._handlers["help"]      = info.help_text

        # ── Média ─────────────────────────────────────────
        self._handlers["media_pause"] = media.pause
        self._handlers["media_play"]  = media.play
        self._handlers["media_next"]  = media.next_track
        self._handlers["media_prev"]  = media.prev_track

        # ── Fallback ──────────────────────────────────────
        self._handlers["ai_fallback"]  = fb.respond
        self._handlers["ai_question"]   = fb.respond

    def execute(self, intent: Dict[str, Any], raw_text: str) -> str:
        intent_type = intent.get("type", "ai_fallback")
        entities    = intent.get("entities", {})
        handler     = self._handlers.get(intent_type)

        if handler is None:
            logger.warning(f"Aucun handler : {intent_type}")
            return f"Je ne sais pas gérer : '{raw_text}'"

        try:
            logger.info(f"Handler '{intent_type}' | entités={entities}")
            return handler(entities, raw_text)
        except Exception as e:
            logger.error(f"Erreur handler '{intent_type}' : {e}", exc_info=True)
            return f"Erreur : {str(e)}"

    def register(self, intent_type: str, handler):
        """Enregistre un handler custom (pour les commandes JSON)"""
        self._handlers[intent_type] = handler
        logger.info(f"Handler custom : {intent_type}")
