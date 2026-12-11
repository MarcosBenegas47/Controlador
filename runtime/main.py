
from pathlib import Path
from serial_manager import SerialManager
from obs_manager import OBSManager
from action_manager import ActionManager
from config_manager import ConfigManager
from config_watcher import ConfigWatcher
from system_manager import SystemManager

import json
import sys
import time
import subprocess

from PyQt6 import QtCore, QtGui, QtWidgets
from PyQt6.QtCore import QLockFile


def handle_event(event, data, config_manager, action_manager):

    if event == "READY":
        print("Arduino inicializado correctamente")

    elif event == "BUTTON":

        button_id = data["id"]
        action = data["event"]

        print(f"Boton {button_id}: {action}")

        if action != "PRESS":
            return

        button_config = config_manager.get_button_action(button_id)

        if not button_config:
            print(f"El boton {button_id} no tiene una accion configurada")
            return

        action_type = button_config.get("type")

        if (
            action_type not in action_manager.SYSTEM_ACTIONS
            and not action_manager.obs.connected
        ):
            print("OBS no está conectado. No se puede ejecutar la acción.")
            return

        try:
            print(f"Ejecutando accion: {action_type}")
            action_manager.execute(button_config)

        except Exception as error:
            print(f"Error ejecutando la accion: {error}")

    elif event == "PONG":
        print("Arduino responde correctamente")


class RuntimeController:

    def __init__(
        self,
        app,
        project_path,
        config_watcher,
        serial_manager,
        obs_manager
    ):
        self.app = app
        self.project_path = project_path
        self.config_watcher = config_watcher
        self.serial_manager = serial_manager
        self.obs_manager = obs_manager

        self.next_obs_check = 0
        self.closing = False
        self.configurator_process = None

        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.supervisar)
        self.timer.start(500)

        self.crear_bandeja()

    def crear_bandeja(self):

        self.tray = QtWidgets.QSystemTrayIcon(self.app)

        # Icono temporal del sistema.
        # Más adelante podemos reemplazarlo por el logo del proyecto.
        icono = self.app.style().standardIcon(
            QtWidgets.QStyle.StandardPixmap.SP_ComputerIcon
        )

        self.tray.setIcon(icono)
        self.tray.setToolTip("Controlador OBS - En ejecución")

        menu = QtWidgets.QMenu()

        abrir_config = QtGui.QAction(
            "Abrir configurador",
            self.app
        )
        abrir_config.triggered.connect(self.abrir_configurador)

        menu.addAction(abrir_config)
        menu.addSeparator()

        salir = QtGui.QAction("Salir", self.app)
        salir.triggered.connect(self.salir)

        menu.addAction(salir)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self.al_activar_icono)

        self.tray.show()

        print("Icono de Runtime iniciado en la bandeja del sistema.")

    def al_activar_icono(self, reason):

        if reason == QtWidgets.QSystemTrayIcon.ActivationReason.DoubleClick:
            self.abrir_configurador()

    def abrir_configurador(self):

        # Evitar abrir varias ventanas desde el icono.
        if (
            self.configurator_process is not None
            and self.configurator_process.poll() is None
        ):
            return

        configurador = self.project_path / "app.py"

        if not configurador.exists():
            print("No se encontró app.py")
            return

        python_path = Path(sys.executable)
        if sys.platform == "win32":
            python_path = python_path.with_name("pythonw.exe")
        opciones = {}

        if sys.platform == "win32":

            pythonw = python_path.with_name("pythonw.exe")

            if pythonw.exists():
                python_path = pythonw

            opciones["creationflags"] = (
                subprocess.DETACHED_PROCESS
                | subprocess.CREATE_NEW_PROCESS_GROUP
            )

        elif sys.platform.startswith("linux"):
            opciones["start_new_session"] = True

        try:
            self.configurator_process = subprocess.Popen(
                [str(python_path), str(configurador)],
                cwd=str(self.project_path),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                **opciones
            )

            print("Configurador iniciado.")

        except Exception as error:
            print(f"Error abriendo el configurador: {error}")

    def supervisar(self):

        if self.closing:
            return

        current_time = time.monotonic()

        # Supervisar OBS cada 3 segundos.
        if current_time >= self.next_obs_check:

            try:
                if not self.obs_manager.check_connection():

                    print("\nIntentando conectar con OBS...")

                    if self.obs_manager.connect():
                        self.obs_manager.get_scenes()
                        print("Conectado a OBS.")

            except Exception as error:
                print(f"Error supervisando OBS: {error}")

            self.next_obs_check = time.monotonic() + 3

        # Supervisar Arduino.
        if not self.serial_manager.running:

            print("\nBuscando controlador...")

            try:
                port = self.serial_manager.find_arduino()

                if port:
                    print(f"Controlador conectado en {port}")
                else:
                    print("Arduino no encontrado.")

            except Exception as error:
                print(f"Error buscando Arduino: {error}")

    def salir(self):

        print("\nCerrando Runtime...")
        self.app.quit()

    def shutdown(self):

        if self.closing:
            return

        self.closing = True

        print("Deteniendo Runtime...")

        self.timer.stop()

        # Detener el observador de configuración.
        try:
            self.config_watcher.stop()
            print("ConfigWatcher detenido.")
        except Exception as error:
            print(f"Error deteniendo ConfigWatcher: {error}")

        # Desconectar Arduino.
        try:
            self.serial_manager.disconnect()
            print("Arduino desconectado.")
        except Exception as error:
            print(f"Error desconectando Arduino: {error}")

        # Desconectar OBS si OBSManager dispone de ese método.
        try:
            desconectar = getattr(self.obs_manager, "disconnect", None)

            if callable(desconectar):
                desconectar()
                print("OBS desconectado.")

        except Exception as error:
            print(f"Error desconectando OBS: {error}")

        # Cerrar el configurador si fue abierto desde la bandeja.
        if (
            self.configurator_process is not None
            and self.configurator_process.poll() is None
        ):
            try:
                self.configurator_process.terminate()
                self.configurator_process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.configurator_process.kill()
            except Exception as error:
                print(f"Error cerrando configurador: {error}")

        self.tray.hide()

        print("Runtime cerrado.")


def main():

    print("=== STREAM DECK ===")

    app = QtWidgets.QApplication(sys.argv)
    app.setApplicationName("Controlador OBS")
    app.setQuitOnLastWindowClosed(False)

    project_path = Path(__file__).resolve().parent.parent

    # Evitar múltiples instancias.
    lock_path = project_path / "runtime" / "runtime.lock"
    runtime_lock = QLockFile(str(lock_path))

    if not runtime_lock.tryLock(0):
        print("El runtime ya está funcionando.")
        return

    config_watcher = None
    runtime = None

    try:

        # Configuración de botones.
        config_path = project_path / "config" / "buttons.json"

        config_manager = ConfigManager(config_path)
        config_manager.load_config()

        config_watcher = ConfigWatcher(config_manager)
        config_watcher.start()

        print("Configuración cargada correctamente.")

        # Configuración de OBS.
        obs_config_path = project_path / "config" / "obs_config.json"

        with open(obs_config_path, "r", encoding="utf-8") as file:
            obs_config = json.load(file)

        obs_host = obs_config["host"]
        obs_port = int(obs_config["port"])
        obs_password = obs_config.get("password", "")

        if not obs_host.strip():
            raise ValueError("El host de OBS está vacío")

        obs_manager = OBSManager(
            host=obs_host,
            port=obs_port,
            password=obs_password
        )

        system_manager = SystemManager()

        action_manager = ActionManager(
            obs_manager,
            system_manager
        )

        # Arduino.
        manager = SerialManager(
            on_event=lambda event, data: handle_event(
                event,
                data,
                config_manager,
                action_manager
            )
        )

        print("\n=== INICIANDO RUNTIME ===")

        runtime = RuntimeController(
            app,
            project_path,
            config_watcher,
            manager,
            obs_manager
        )

        app.aboutToQuit.connect(runtime.shutdown)

        return app.exec()

    except Exception as error:
        print(f"Error iniciando Runtime: {error}")
        return 1

    finally:

        if runtime:
            runtime.shutdown()
        elif config_watcher:
            config_watcher.stop()

        runtime_lock.unlock()

        print("Bloqueo de Runtime liberado.")


if __name__ == "__main__":
    sys.exit(main())
