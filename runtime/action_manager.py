
class ActionManager:
    SYSTEM_ACTIONS = {
    "shutdown",
    "restart",
    "suspend",
    "lock_screen",
    "logout",
    "volume_up",
    "volume_down",
    "volume_mute",
    "brightness_up",
    "brightness_down",
    "set_brightness",
    "keyboard_light_up",
    "keyboard_light_down",
    "keyboard_light_toggle",
    "set_keyboard_light",
    "media_play_pause",
    "media_next",
    "media_previous",
    "media_stop",
    "open_app_launcher",
    "show_desktop",
    "show_task_view",
    "switch_window",
    "next_virtual_desktop",
    "previous_virtual_desktop",
    "open_file_manager",
    "open_system_settings"
    }

    def __init__(self, obs_manager,system_manager):
        self.obs = obs_manager
        self.system = system_manager

    def validate_action(self, action):
        """Valida los datos de una acción antes de ejecutarla."""

        if not isinstance(action, dict):
            raise ValueError("La acción debe ser un diccionario.")

        action_type = action.get("type")

        required_fields = {
            "set_scene": ["scene"],
            "toggle_source": ["scene", "source"],
            "set_source_visibility": ["scene", "source", "enabled"],
            "toggle_mute": ["input"],
            "set_mute": ["input", "muted"],
            "set_volume": ["input", "volume"],
            "toggle_recording": [],
            "start_recording": [],
            "stop_recording": [],
            "toggle_streaming": [],
            "start_streaming": [],
            "stop_streaming": []
        }

        if action_type not in required_fields:
            raise ValueError(f"Acción desconocida: {action_type}")

        for field in required_fields[action_type]:
            if field not in action:
                raise ValueError(
                    f"Falta el parámetro '{field}' en la acción '{action_type}'."
                )

        if action_type in ("set_mute", "set_source_visibility"):
            field = "muted" if action_type == "set_mute" else "enabled"

            if not isinstance(action[field], bool):
                raise ValueError(f"El parámetro '{field}' debe ser booleano.")

        if action_type == "set_volume":
            volume = action["volume"]

            if isinstance(volume, bool) or not isinstance(volume, (int, float)):
                raise ValueError("El volumen debe ser numérico.")

            if not 0 <= volume <= 1:
                raise ValueError("El volumen debe estar entre 0 y 1.")

        for field in ("scene", "source", "input"):
            if field in action:
                if not isinstance(action[field], str) or not action[field].strip():
                    raise ValueError(
                        f"El parámetro '{field}' debe ser un texto no vacío."
                    )

    def execute(self, action):
        """
        Recibe una acción en formato diccionario
        y ejecuta el método correspondiente de OBS.
        """

        action_type = action.get("type")

        if action_type in self.SYSTEM_ACTIONS:
            return self.system.execute(action)

        self.validate_action(action)

        # =========================
        # ESCENAS
        # =========================

        if action_type == "set_scene":
            self.obs.set_scene(action["scene"])

        # =========================
        # FUENTES
        # =========================

        elif action_type == "toggle_source":
            scene = action["scene"]
            source_name = action["source"]

            sources = self.obs.get_sources(scene)

            source = next(
                (item for item in sources
                 if item["sourceName"] == source_name),
                None
            )

            if source is None:
                raise ValueError(f"No se encontró la fuente: {source_name}")

            new_state = not source["sceneItemEnabled"]

            self.obs.set_source_visibility(
                scene,
                source["sceneItemId"],
                new_state
            )

        elif action_type == "set_source_visibility":
            scene = action["scene"]
            source_name = action["source"]
            enabled = action["enabled"]

            sources = self.obs.get_sources(scene)

            source = next(
                (item for item in sources
                 if item["sourceName"] == source_name),
                None
            )

            if source is None:
                raise ValueError(f"No se encontró la fuente: {source_name}")

            self.obs.set_source_visibility(
                scene,
                source["sceneItemId"],
                enabled
            )

        # =========================
        # AUDIO
        # =========================

        elif action_type == "toggle_mute":
            return self.obs.toggle_input_mute(action["input"])

        elif action_type == "set_mute":
            self.obs.set_input_mute(
                action["input"],
                action["muted"]
            )

        elif action_type == "set_volume":
            self.obs.set_input_volume(
                action["input"],
                action["volume"]
            )

        # =========================
        # GRABACION
        # =========================

        elif action_type == "toggle_recording":
            return self.obs.toggle_recording()

        elif action_type == "start_recording":
            return self.obs.start_recording()

        elif action_type == "stop_recording":
            return self.obs.stop_recording()

        # =========================
        # TRANSMISION
        # =========================

        elif action_type == "toggle_streaming":
            return self.obs.toggle_streaming()

        elif action_type == "start_streaming":
            return self.obs.start_streaming()

        elif action_type == "stop_streaming":
            return self.obs.stop_streaming()
