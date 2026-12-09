
from pathlib import Path
from serial_manager import SerialManager
from obs_manager import OBSManager
from action_manager import ActionManager
from config_manager import ConfigManager
import time
import json
from PyQt6.QtCore import QLockFile
from config_watcher import ConfigWatcher
from system_manager import SystemManager
# Configuracion temporal de los botones



def handle_event(event, data, config_manager, action_manager):

    if event == "READY":
        print("Arduino inicializado correctamente")

    elif event == "BUTTON":

        button_id = data["id"]
        action = data["event"]

        print(f"Boton {button_id}: {action}")

        # Ejecutar solamente al presionar
        if action != "PRESS":
            return

        # Buscar la configuracion del boton
        button_config = config_manager.get_button_action(button_id)

        if not button_config:
            print(f"El boton {button_id} no tiene una accion configurada")
            return
        action_type = button_config.get("type")
        print(f"Tipo de acción: {action_type}")
        print(f"¿Es acción del sistema?: {action_type in action_manager.SYSTEM_ACTIONS}")

        # Las acciones de OBS requieren conexión.
        
        # Las acciones del sistema operativo no.
        if (
            action_type not in action_manager.SYSTEM_ACTIONS
            and not action_manager.obs.connected
        ):
            print("OBS no está conectado. No se puede ejecutar la acción.")
            return
        try:
            print(f"Ejecutando accion: {button_config['type']}")
            action_manager.execute(button_config)

        except Exception as error:
            print(f"Error ejecutando la accion: {error}")



    
    elif event == "PONG":
        print("Arduino responde correctamente")


def main():


    print("=== STREAM DECK ===")
    # CONFIGURACION
    project_path = Path(__file__).resolve().parent.parent

    # Evitar múltiples instancias del runtime
    lock_path = project_path / "runtime" / "runtime.lock"
    runtime_lock = QLockFile(str(lock_path))

    if not runtime_lock.tryLock(0):
        print("El runtime ya está funcionando.")
        return
    
    config_path = project_path / "config" / "buttons.json"
    
    config_manager = ConfigManager(config_path)
    try:
        config_manager.load_config()
        config_watcher = ConfigWatcher(config_manager)
        config_watcher.start()
        print("Configuracion cargada correctamente")
    except Exception as error:
        print(f"Error cargando la configuracion: {error}")
        return
    # CONFIGURACION DE OBS
    obs_config_path = project_path / "config" / "obs_config.json"

    try:
        with open(obs_config_path, "r", encoding="utf-8") as file:
            obs_config = json.load(file)

        obs_host = obs_config["host"]
        obs_port = int(obs_config["port"])
        obs_password = obs_config.get("password", "")

        if not obs_host.strip():
            raise ValueError("El host de OBS está vacío")

        print("Configuracion de OBS cargada correctamente")

    except Exception as error:
        print(f"Error cargando la configuracion de OBS: {error}")
        return
    # Inicializar OBS
    obs_manager = OBSManager(
        host=obs_host,
        port=obs_port,
        password=obs_password
    )
    # if not obs_manager.connect():
    #     print("No se pudo conectar con OBS.")
    #     return
    
    system_manager = SystemManager()

    action_manager = ActionManager(
        obs_manager,
        system_manager
    )

    print()
    obs_manager.get_scenes()

    # Inicializar Arduino

    manager = SerialManager(
        on_event=lambda event, data: handle_event(
            event,
            data,
            config_manager,
            action_manager
        )
    )
    print("\n=== INICIANDO RUNTIME ===")

    # Control de los intentos de conexión con OBS.
    next_obs_check = 0

    try:
        while True:

            current_time = time.monotonic()

            # --------------------------------
            # SUPERVISAR OBS
            # --------------------------------

            if current_time >= next_obs_check:

                if obs_manager.check_connection():
                    pass

                else:
                    print("\nIntentando conectar con OBS...")

                    if obs_manager.connect():
                        obs_manager.get_scenes()

                next_obs_check = time.monotonic() + 3

            # --------------------------------
            # SUPERVISAR ARDUINO
            # --------------------------------

            if not manager.running:

                print("\nBuscando controlador...")

                port = manager.find_arduino()

                if not port:
                    print("Arduino no encontrado.")
                    print("Nuevo intento en 3 segundos...")
                    time.sleep(3)
                    continue

                print(f"Controlador conectado en {port}")

            time.sleep(0.5)

    except KeyboardInterrupt:
        print("\nCerrando runtime...")

    finally:
        config_watcher.stop()
        manager.disconnect()



if __name__ == "__main__":
    main()




