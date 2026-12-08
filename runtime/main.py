
from pathlib import Path
from serial_manager import SerialManager
from obs_manager import OBSManager
from getpass import getpass
from action_manager import ActionManager
from config_manager import ConfigManager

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
        try:
            print(f"Ejecutando accion: {button_config['type']}")
            action_manager.execute(button_config)

        except Exception as error:
            print(f"Error ejecutando la accion: {error}")



    
    elif event == "PONG":
        print("Arduino responde correctamente")


def main():
    password = getpass("Ingrese la contraseña de OBS: ")


    print("=== STREAM DECK ===")
    # CONFIGURACION
    project_path = Path(__file__).resolve().parent.parent
    config_path = project_path / "config" / "buttons.json"
    
    config_manager = ConfigManager(config_path)
    try:
        config_manager.load_config()
        print("Configuracion cargada correctamente")
    except Exception as error:
        print(f"Error cargando la configuracion: {error}")
        return

    # Inicializar OBS
    obs_manager = OBSManager(
        host="localhost",
        port=4455,
        password=password #setear contraseña por terminal
    )

    if not obs_manager.connect():
        print("No se pudo conectar con OBS.")
        return
    
    action_manager = ActionManager(obs_manager)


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

    print("\nPuertos disponibles:\n")
    manager.list_ports()

    port = input("\nIngrese el puerto Arduino: ")

    if not manager.connect(port):
        return

    print("\nComunicacion establecida.")
    print("Comandos disponibles:")
    print("1 - Enviar PING")
    print("2 - Salir")

    try:
        while True:

            command = input("\n> ")

            if command == "1":
                manager.send_command("PING")

            elif command == "2":
                break

    except KeyboardInterrupt:
        pass

    finally:
        manager.disconnect()


if __name__ == "__main__":
    main()




