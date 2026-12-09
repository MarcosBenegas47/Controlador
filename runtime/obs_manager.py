
import obsws_python as obs
import socket

class OBSManager:

    def __init__(self, host="localhost", port=4455, password=""):
        self.host = host
        self.port = port
        self.password = password

        self.client = None
        self.connected = False

    def connect(self):
        """Establece la conexión con OBS mediante WebSocket."""

        if self.check_connection():
            return True

        try:
            # Comprobar si el puerto de OBS está disponible.
            # Evita generar tracebacks por conexiones rechazadas.
            with socket.create_connection(
                (self.host, self.port),
                timeout=1
            ):
                pass

            self.client = obs.ReqClient(
                host=self.host,
                port=self.port,
                password=self.password,
                timeout=3
            )

            version = self.client.get_version()

            self.connected = True

            print("Conectado correctamente a OBS")
            print(f"OBS Version: {version.obs_version}")
            print(f"WebSocket Version: {version.obs_web_socket_version}")

            return True

        except OSError:
            self.client = None
            self.connected = False
            return False

        except Exception as error:
            self.client = None
            self.connected = False
            print(f"Error conectando con OBS: {error}")
            return False



    def get_scenes(self):
        """Obtiene las escenas disponibles en OBS."""

        if not self.connected:
            print("OBS no esta conectado")
            return []

        try:
            response = self.client.get_scene_list()

            scenes = [
                scene["sceneName"]
                for scene in response.scenes
            ]

            print("Escenas disponibles:")

            for scene in scenes:
                print(f"- {scene}")

            return scenes

        except Exception as error:
            print(f"Error obteniendo escenas: {error}")
            return []
    # ============================
    #         Escenas
    # ============================
    def set_scene(self, scene_name):
        """Cambia la escena activa de OBS."""

        if not self.connected:
            print("OBS no esta conectado")
            return False

        try:
            self.client.set_current_program_scene(
                scene_name
            )

            print(f"Escena activada: {scene_name}")
            return True

        except Exception as error:
            print(f"Error cambiando escena: {error}")
            return False
    # ========================================
    #                 Fuentes
    # ========================================
    def get_sources(self, scene_name):
            """Obtiene las fuentes de una escena."""
    
            if not self.connected:
                print("OBS no esta conectado")
                return False

            try:
                response = self.client.get_scene_item_list(scene_name)

                sources = response.scene_items

                print(f"\nFuentes de la escena: {scene_name}")

                for source in sources:
                    print(
                        f"ID: {source['sceneItemId']} | "
                        f"Nombre: {source['sourceName']} | "
                        f"Visible: {source['sceneItemEnabled']}"
                    )

                return sources

            except Exception as error:
                print(f"Error obteniendo fuentes: {error}")
                return []

    def set_source_visibility(self, scene_name, source_id, enabled):
        """Activa o desactiva la visibilidad de una fuente."""

        if not self.connected:
            print("OBS no esta conectado")
            return False

        try:
            self.client.set_scene_item_enabled(
                scene_name,
                source_id,
                enabled
            )

            estado = "visible" if enabled else "oculta"

            print(f"Fuente {source_id}: {estado}")
            return True

        except Exception as error:
            print(f"Error modificando fuente: {error}")
            return False
    
    # =========================
    # AUDIO
    # =========================

    def get_audio_inputs(self):
        """Obtiene las entradas disponibles de OBS."""
        response = self.client.get_input_list()

        return [
            {
                "name": item["inputName"],
                "kind": item["inputKind"]
            }
            for item in response.inputs
        ]

    def get_input_mute(self, input_name):
        """Consulta si una entrada está silenciada."""
        response = self.client.get_input_mute(input_name)
        return response.input_muted

    def set_input_mute(self, input_name, muted):
        """Silencia o activa una entrada."""
        self.client.set_input_mute(input_name, muted)

    def toggle_input_mute(self, input_name):
        """Alterna el silencio de una entrada."""
        response = self.client.toggle_input_mute(input_name)
        return response.input_muted

    def get_input_volume(self, input_name):
        """Obtiene el volumen de una entrada."""
        response = self.client.get_input_volume(input_name)

        return {
            "multiplier": response.input_volume_mul,
            "db": response.input_volume_db
        }

    def set_input_volume(self, input_name, volume):
        """
        Establece el volumen mediante un multiplicador.
        1.0 = 100%, 0.5 = 50%, 2.0 = 200%.
        """
        if not 0 <= volume <= 20:
            raise ValueError("El volumen debe estar entre 0 y 20")

        self.client.set_input_volume(input_name, vol_mul=volume)

    # =========================
    # GRABACION
    # =========================

    def get_recording_status(self):
        """Consulta el estado de la grabación."""
        response = self.client.get_record_status()
        return response.output_active

    def start_recording(self):
        """Inicia la grabación."""
        if self.get_recording_status():
            return False

        self.client.start_record()
        return True

    def stop_recording(self):
        """Detiene la grabación."""
        if not self.get_recording_status():
            return False

        self.client.stop_record()
        return True

    def toggle_recording(self):
        """Alterna entre iniciar y detener la grabación."""
        if self.get_recording_status():
            return self.stop_recording()

        return self.start_recording()

    # =========================
    # TRANSMISION
    # =========================

    def get_streaming_status(self):
        """Consulta el estado de la transmisión."""
        response = self.client.get_stream_status()
        return response.output_active

    def start_streaming(self):
        """Inicia la transmisión."""
        if self.get_streaming_status():
            return False

        self.client.start_stream()
        return True

    def stop_streaming(self):
        """Detiene la transmisión."""
        if not self.get_streaming_status():
            return False

        self.client.stop_stream()
        return True

    def toggle_streaming(self):
        """Alterna entre iniciar y detener la transmisión."""
        if self.get_streaming_status():
            return self.stop_streaming()

        return self.start_streaming()
    
    def check_connection(self):
        """Comprueba si OBS sigue respondiendo."""
        if not self.connected or self.client is None:
            return False

        try:
            self.client.get_version()
            return True

        except Exception:
            print("Se perdió la conexión con OBS.")
            self.client = None
            self.connected = False
            return False