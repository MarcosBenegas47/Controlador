
from obs_manager import OBSManager


def main():

    print("=== PRUEBA DE OBS ===")

    obs_manager = OBSManager(
        host="localhost",
        port=4455,
        password="02101999"
    )

    if obs_manager.connect():
        print()

        scenes = obs_manager.get_scenes()

        print(f"\nSe encontraron {len(scenes)} escenas.")


if __name__ == "__main__":
    main()
