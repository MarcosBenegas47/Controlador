
import threading
import time


class ConfigWatcher:

    def __init__(self, config_manager, interval=0.5):
        self.config_manager = config_manager
        self.interval = interval

        self.running = False
        self.thread = None

    def start(self):
        """Inicia el monitoreo en segundo plano."""

        if self.running:
            return

        self.running = True

        self.thread = threading.Thread(
            target=self._watch_loop,
            daemon=True
        )

        self.thread.start()

        print("Monitor de configuración iniciado.")

    def _watch_loop(self):
        """Comprueba periódicamente si cambió el archivo."""

        while self.running:

            self.config_manager.check_for_changes()

            time.sleep(self.interval)

    def stop(self):
        """Detiene el monitoreo."""

        self.running = False

        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=2)

        print("Monitor de configuración detenido.")
