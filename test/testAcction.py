
from obs_manager import OBSManager
from getpass import getpass

password = getpass("Contraseña OBS: ")

obs = OBSManager(
    host="localhost",
    port=4455,
    password=password
)

if not obs.connect():
    print("No se pudo conectar con OBS")
    exit()

# AUDIO
print("\n=== AUDIO ===")

inputs = obs.get_audio_inputs()
print("Entradas disponibles:", inputs)

input_name = input("Nombre de la entrada de audio: ")

print("Silenciado:", obs.get_input_mute(input_name))
print("Volumen:", obs.get_input_volume(input_name))

# GRABACION
print("\n=== GRABACION ===")

print("Grabando:", obs.get_recording_status())

# TRANSMISION
print("\n=== TRANSMISION ===")

print("Transmitiendo:", obs.get_streaming_status())
