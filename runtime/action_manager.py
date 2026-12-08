class ActionManager: 
    def __init__(self, obs_manager):
        self.obs = obs_manager
    def execute(self, action):
        """
        Recibe una acción en formato diccionario
        y ejecuta el método correspondiente de OBS.
        """
        action_type = action.get("type")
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
                raise ValueError(f"No se encontro la fuente: {source_name}")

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
                raise ValueError(f"No se encontro la fuente: {source_name}")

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

        else:
            raise ValueError(f"Accion desconocida: {action_type}")

