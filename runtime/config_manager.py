
import json
from pathlib import Path


class ConfigManager:

    def __init__(self, config_path):
        self.config_path = Path(config_path)
        self.config = {
            "buttons": {}
        }

    def load_config(self):
        """Carga la configuración desde el archivo JSON."""

        if not self.config_path.exists():
            self.save_config()
            return self.config

        try:
            with self.config_path.open("r", encoding="utf-8") as file:
                self.config = json.load(file)

            return self.config

        except json.JSONDecodeError as error:
            raise ValueError(
                f"El archivo de configuración no es un JSON válido: {error}"
            )

    def save_config(self):
        """Guarda la configuración actual en el archivo JSON."""

        self.config_path.parent.mkdir(parents=True, exist_ok=True)

        with self.config_path.open("w", encoding="utf-8") as file:
            json.dump(
                self.config,
                file,
                indent=4,
                ensure_ascii=False
            )

    def get_button_action(self, button_id):
        """Obtiene la acción asignada a un botón."""

        return self.config["buttons"].get(str(button_id))

    def set_button_action(self, button_id, action):
        """Asigna o modifica la acción de un botón."""

        self.config["buttons"][str(button_id)] = action
        self.save_config()

    def remove_button_action(self, button_id):
        """Elimina la acción asignada a un botón."""

        self.config["buttons"].pop(str(button_id), None)
        self.save_config()
