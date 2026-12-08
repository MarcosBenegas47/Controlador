from serial_manager import SerialManager

manager = SerialManager()

try:
    port = manager.find_arduino()

    if port:
        print(f"\nControlador detectado: {port}")
    else:
        print("\nNo se encontró el controlador")

finally:
    manager.disconnect()