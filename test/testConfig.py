
from config_manager import ConfigManager

config = ConfigManager("../config/buttons.json")

# Cargar configuración
config.load_config()

# Consultar botón 1
action = config.get_button_action(1)
print("Accion del boton 1:", action)

# Modificar botón 2
config.set_button_action(2, {
    "type": "toggle_streaming"
})

# Consultar nuevamente
print("Nueva accion del boton 2:", config.get_button_action(2))

# Eliminar una asignación
config.remove_button_action(4)
