
import threading
import time


class ConfigWatcher:

    def __init__(self, config_manager, interval=0.5, debounce=0.5):
        self.config_manager = config_manager
        self.interval = interval
        self.debounce = debounce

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

        config_path = self.config_manager.config_path

        try:
            stat = config_path.stat()
            observed_signature = (stat.st_mtime_ns, stat.st_size)
        except OSError:
            observed_signature = None

        pending_change = False
        last_change_time = 0

        while self.running:

            try:
                if config_path.exists():

                    stat = config_path.stat()
                    current_signature = (stat.st_mtime_ns, stat.st_size)

                    # Detectar un cambio nuevo
                    if current_signature != observed_signature:
                        observed_signature = current_signature
                        pending_change = True
                        last_change_time = time.monotonic()

                    # Esperar a que el archivo permanezca estable
                    if pending_change:
                        elapsed = time.monotonic() - last_change_time

                        if elapsed >= self.debounce:

                            if self.config_manager.check_for_changes():
                                pending_change = False

            except OSError as error:
                print(f"Error monitoreando configuración: {error}")

            time.sleep(self.interval)

    def stop(self):
        """Detiene el monitoreo."""

        self.running = False

        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=2)

        print("Monitor de configuración detenido.")
    