
import json
from pathlib import Path
import threading


class ConfigManager:

    def __init__(self, config_path):
        self.config_path = Path(config_path)

        self.config = {
            "buttons": {}
        }

        # Bloqueo para proteger el acceso a la configuración
        self.lock = threading.RLock()

        # Última modificación conocida del archivo
        self.last_modified = None

    def load_config(self):
        """Carga la configuración desde el archivo JSON."""

        with self.lock:

            if not self.config_path.exists():
                self.save_config()
                return self.config

            try:
                with self.config_path.open("r", encoding="utf-8") as file:
                    new_config = json.load(file)

                # Actualizamos la configuración solamente si el JSON es válido
                self.config = new_config

                # Guardamos la fecha de modificación
                self.last_modified = self.config_path.stat().st_mtime_ns

                return self.config

            except json.JSONDecodeError as error:
                raise ValueError(
                    f"El archivo de configuración no es un JSON válido: {error}"
                )

    def save_config(self):
        """Guarda la configuración actual en el archivo JSON."""

        with self.lock:

            self.config_path.parent.mkdir(parents=True, exist_ok=True)

            with self.config_path.open("w", encoding="utf-8") as file:
                json.dump(
                    self.config,
                    file,
                    indent=4,
                    ensure_ascii=False
                )

            # Actualizamos la fecha de modificación
            self.last_modified = self.config_path.stat().st_mtime_ns

    def check_for_changes(self):
        """Comprueba si el archivo JSON fue modificado externamente."""

        with self.lock:

            if not self.config_path.exists():
                return False

            current_modified = self.config_path.stat().st_mtime_ns

            if self.last_modified is None:
                self.last_modified = current_modified
                return False

            if current_modified != self.last_modified:
                try:
                    self.load_config()
                    print("Configuración actualizada correctamente.")
                    return True

                except (ValueError, OSError) as error:
                    print(f"Error recargando la configuración: {error}")

            return False

    def get_button_action(self, button_id):
        """Obtiene la acción asignada a un botón."""

        with self.lock:
            return self.config["buttons"].get(str(button_id))

    def set_button_action(self, button_id, action):
        """Asigna o modifica la acción de un botón."""

        with self.lock:
            self.config["buttons"][str(button_id)] = action
            self.save_config()

    def remove_button_action(self, button_id):
        """Elimina la acción asignada a un botón."""

        with self.lock:
            self.config["buttons"].pop(str(button_id), None)
            self.save_config()
