
from getpass import getpass
from obs_manager import OBSManager
from action_manager import ActionManager

password = getpass("Contraseña OBS: ")

obs = OBSManager(
    host="localhost",
    port=4455,
    password=password
)

if not obs.connect():
    print("No se pudo conectar con OBS")
    exit()

actions = ActionManager(obs)

# Prueba: cambiar escena
actions.execute({
    "type": "set_scene",
    "scene": "Scene 2"
})

# Prueba: silenciar micrófono
actions.execute({
    "type": "toggle_mute",
    "input": "Mic/Aux"
})

# Prueba: modificar volumen
actions.execute({
    "type": "set_volume",
    "input": "Mic/Aux",
    "volume": 0.5
})

print("Pruebas finalizadas")
