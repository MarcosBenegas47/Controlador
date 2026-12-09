
import serial
import serial.tools.list_ports

import threading
import time


class SerialManager:

    def __init__(self, on_event=None):
        self.connection = None
        self.reader_thread = None
        self.running = False
        self.arduino_ready = False
        self.on_event = on_event
        self.write_lock = threading.Lock()

    def list_ports(self):
        """Devuelve los puertos seriales disponibles."""

        ports = serial.tools.list_ports.comports()

        # for port in ports:
        #     print(
        #         f"Puerto: {port.device} | "
        #         f"Descripcion: {port.description}"
        #     )

        return list(ports)

    def connect(self, port):
        """Establece la conexion con Arduino."""

        if self.connection and self.connection.is_open:
            self.disconnect()

        try:
             # Reiniciamos el estado de detección
            self.arduino_ready = False

            self.connection = serial.Serial(
                port=port,
                baudrate=115200,
                timeout=0.1,
                write_timeout=1
            )

            # Arduino UNO puede reiniciarse al abrir Serial.
            time.sleep(2)

            self.running = True

            self.reader_thread = threading.Thread(
                target=self._read_loop,
                daemon=True
            )

            self.reader_thread.start()

            print(f"Conectado a {port}")

            return True

        except serial.SerialException as error:
            print(f"Error de conexion: {error}")
            self.connection = None
            return False

    def _read_loop(self):
        """Lee continuamente los mensajes de Arduino."""

        while self.running:

            try:
                if not self.connection or not self.connection.is_open:
                    break

                line = self.connection.readline()

                if not line:
                    continue

                message = line.decode(
                    "utf-8",
                    errors="replace"
                ).strip()

                if message:
                    self._process_message(message)

            except (serial.SerialException, OSError) as error:
                print(f"Se perdio la conexion: {error}")
                break

        self.running = False

    def _process_message(self, message):
        """Interpreta los mensajes recibidos."""

        print(f"Arduino -> PC: {message}")

        parts = message.split(":")

        if parts[0] == "READY":
            self.arduino_ready = True
            self._emit("READY", parts[1:])

        elif parts[0] == "BTN" and len(parts) == 3:
            button_id = int(parts[1])
            event_type = parts[2]

            self._emit("BUTTON", {
                "id": button_id,
                "event": event_type
            })

        elif message == "PONG":
            self._emit("PONG", None)

    def send_command(self, command):
        """Envia un comando a Arduino."""

        if not self.connection or not self.connection.is_open:
            print("Arduino no esta conectado")
            return False

        try:
            with self.write_lock:
                self.connection.write(
                    f"{command}\n".encode("utf-8")
                )

            return True

        except (serial.SerialException, OSError) as error:
            print(f"Error enviando comando: {error}")
            return False

    def _emit(self, event, data):
        """Notifica eventos al resto del programa."""

        if self.on_event:
            self.on_event(event, data)

    def disconnect(self):
        """Cierra la conexion."""

        self.running = False

        if self.connection:
            if self.connection.is_open:
                self.connection.close()

        print("Conexion cerrada")
    
    
    def find_arduino(self):
        """Busca automáticamente nuestro Arduino."""

        ports = self.list_ports()

        for port in ports:

            # Ignorar dispositivos que no parecen ser USB.
            if port.vid is None and port.pid is None:
                continue

            print(f"\nProbando dispositivo: {port.device}")
            print(f"Descripción: {port.description}")

            if not self.connect(port.device):
                continue

            # Esperar a recibir READY.
            timeout = time.time() + 3

            while time.time() < timeout:
                if self.arduino_ready:
                    print(f"Arduino encontrado en {port.device}")
                    return port.device

                time.sleep(0.1)

            print(f"{port.device} no es nuestro controlador")
            self.disconnect()

        return None


