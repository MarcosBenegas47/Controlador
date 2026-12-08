
from getpass import getpass
from obs_manager import OBSManager


def main():

    print("=== PRUEBA DE OBS ===")

    password = getpass("Ingrese la contraseña de OBS: ")

    obs_manager = OBSManager(
        host="localhost",
        port=4455,
        password=password
    )

    if not obs_manager.connect():
        return

    scenes = obs_manager.get_scenes()

    if not scenes:
        return

    print("\nEscenas disponibles:")

    for index, scene in enumerate(scenes):
        print(f"{index + 1} - {scene}")

    option = int(input("\nSeleccione una escena: "))

    if option < 1 or option > len(scenes):
        print("Opcion invalida")
        return

    selected_scene = scenes[option - 1]

    sources = obs_manager.get_sources(selected_scene)

    print(f"\nSe encontraron {len(sources)} fuentes.")


if __name__ == "__main__":
    main()
