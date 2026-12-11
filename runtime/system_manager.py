
import os
import re
import glob
import platform
import shutil
import subprocess
from pathlib import Path


class SystemManager:

    SYSTEM_ACTIONS = {
        "shutdown",
        "restart",
        "suspend",
        "lock_screen",
        "logout",
        "volume_up",
        "volume_down",
        "volume_mute",
        "brightness_up",
        "brightness_down",
        "set_brightness",
        "keyboard_light_up",
        "keyboard_light_down",
        "keyboard_light_toggle",
        "set_keyboard_light",
        "media_play_pause",
        "media_next",
        "media_previous",
        "media_stop",
        "open_app_launcher",
        "show_desktop",
        "show_task_view",
        "switch_window",
        "next_virtual_desktop",
        "previous_virtual_desktop",
        "open_file_manager",
        "open_system_settings",    
        "open_application",
        "open_path",
        "open_url"
    }

    def __init__(self):

        system = platform.system()

        supported_systems = {
            "Windows": "windows",
            "Linux": "linux",
            "Darwin": "macos"
        }

        self.system = supported_systems.get(system, "unknown")

        if self.system == "unknown":
            print(f"Sistema operativo no reconocido: {system}")
        else:
            print(f"Sistema operativo detectado: {self.system}")

    # =====================================================
    # EJECUCIÓN Y VALIDACIÓN
    # =====================================================

    def execute(self, action):

        if not isinstance(action, dict):
            raise ValueError("La acción debe ser un diccionario.")

        action_type = action.get("type")

        if action_type not in self.SYSTEM_ACTIONS:
            raise ValueError(f"Acción del sistema desconocida: {action_type}")

        if action_type == "set_brightness":
            self._validate_percentage(action, "brightness")

        if action_type == "set_keyboard_light":
            self._validate_percentage(action, "level")

        method = getattr(self, action_type, None)

        if method is None:
            raise NotImplementedError(
                f"La acción '{action_type}' todavía no está implementada."
            )

        return method(action) if action_type in {
            "set_brightness",
            "set_keyboard_light"
        } else method()

    def _validate_percentage(self, action, field):

        value = action.get(field)

        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"El campo '{field}' debe ser numérico.")

        if not 0 <= value <= 100:
            raise ValueError(f"El campo '{field}' debe estar entre 0 y 100.")

    # =====================================================
    # UTILIDADES
    # =====================================================

    def _run(self, command):

        try:
            result = subprocess.run(
                command,
                check=True,
                capture_output=True,
                text=True
            )
            return result

        except FileNotFoundError:
            raise RuntimeError(
                f"No se encontró el comando necesario: {command[0]}"
            )

        except subprocess.CalledProcessError as error:
            detail = error.stderr.strip() if error.stderr else str(error)

            raise RuntimeError(
                f"Error ejecutando {command[0]}: {detail}"
            )

    def _require_command(self, *commands):

        for command in commands:
            path = shutil.which(command)

            if path:
                return path

        raise RuntimeError(
            f"No se encontró ninguno de estos comandos: {', '.join(commands)}"
        )

    # =====================================================
    # APAGADO, REINICIO Y SESIÓN
    # =====================================================

    def shutdown(self):

        if self.system == "windows":
            return self._run(["shutdown", "/s", "/t", "0"])

        elif self.system == "linux":
            return self._run(["systemctl", "poweroff"])

        elif self.system == "macos":
            return self._run([
                "osascript",
                "-e",
                'tell application "System Events" to shut down'
            ])

        raise RuntimeError("Sistema operativo no compatible.")

    def restart(self):

        if self.system == "windows":
            return self._run(["shutdown", "/r", "/t", "0"])

        elif self.system == "linux":
            return self._run(["systemctl", "reboot"])

        elif self.system == "macos":
            return self._run([
                "osascript",
                "-e",
                'tell application "System Events" to restart'
            ])

        raise RuntimeError("Sistema operativo no compatible.")

    def suspend(self):

        if self.system == "windows":
            return self._run([
                "rundll32.exe",
                "powrprof.dll,SetSuspendState",
                "0,1,0"
            ])

        elif self.system == "linux":
            return self._run(["systemctl", "suspend"])

        elif self.system == "macos":
            return self._run(["pmset", "sleepnow"])

        raise RuntimeError("Sistema operativo no compatible.")

    def lock_screen(self):

        if self.system == "windows":
            return self._run([
                "rundll32.exe",
                "user32.dll,LockWorkStation"
            ])

        elif self.system == "macos":
            command = [
                "/System/Library/CoreServices/Menu Extras/User.menu/Contents/Resources/CGSession",
                "-suspend"
            ]

            if Path(command[0]).exists():
                return self._run(command)

            return self._run([
                "osascript",
                "-e",
                'tell application "System Events" to key code 12 using {control down, command down}'
            ])

        elif self.system == "linux":
            return self._lock_linux()

        raise RuntimeError("Sistema operativo no compatible.")

    def _lock_linux(self):

        try:
            self._run(["loginctl", "lock-session"])
            return
        except RuntimeError:
            pass

        for command in [
            ["gnome-screensaver-command", "--lock"],
            ["xdg-screensaver", "lock"],
            ["dm-tool", "lock"]
        ]:
            try:
                self._run(command)
                return
            except RuntimeError:
                continue

        raise RuntimeError(
            "No se pudo bloquear la sesión en este entorno Linux."
        )

    def logout(self):

        if self.system == "windows":
            return self._run(["shutdown", "/l"])

        elif self.system == "linux":

            desktop = os.environ.get(
                "XDG_CURRENT_DESKTOP", ""
            ).lower()

            if "gnome" in desktop:
                return self._run([
                    "gnome-session-quit",
                    "--logout",
                    "--no-prompt"
                ])

            if "xfce" in desktop:
                return self._run([
                    "xfce4-session-logout",
                    "--logout",
                    "--fast"
                ])

            if "cinnamon" in desktop:
                return self._run([
                    "cinnamon-session-quit",
                    "--logout",
                    "--no-prompt"
                ])

            qdbus = shutil.which("qdbus6") or shutil.which("qdbus")

            if qdbus:
                return self._run([
                    qdbus,
                    "org.kde.ksmserver",
                    "/KSMServer",
                    "logout",
                    "0",
                    "0",
                    "0"
                ])

            raise RuntimeError(
                "No se encontró un método de cierre de sesión compatible."
            )

        elif self.system == "macos":
            return self._run([
                "osascript",
                "-e",
                'tell application "System Events" to log out'
            ])

        raise RuntimeError("Sistema operativo no compatible.")

    # =====================================================
    # VOLUMEN
    # =====================================================

    def volume_up(self):

        if self.system == "windows":
            return self._windows_media_key(0xAF)

        elif self.system == "linux":
            return self._linux_volume("up")

        elif self.system == "macos":
            return self._mac_volume("up")

        raise RuntimeError("Sistema operativo no compatible.")

    def volume_down(self):

        if self.system == "windows":
            return self._windows_media_key(0xAE)

        elif self.system == "linux":
            return self._linux_volume("down")

        elif self.system == "macos":
            return self._mac_volume("down")

        raise RuntimeError("Sistema operativo no compatible.")

    def volume_mute(self):

        if self.system == "windows":
            return self._windows_media_key(0xAD)

        elif self.system == "linux":
            return self._linux_volume("mute")

        elif self.system == "macos":
            return self._mac_volume("mute")

        raise RuntimeError("Sistema operativo no compatible.")

    def _linux_volume(self, operation):

        wpctl = shutil.which("wpctl")
        pactl = shutil.which("pactl")

        if wpctl:
            if operation == "up":
                self._run([
                    "wpctl", "set-volume",
                    "@DEFAULT_AUDIO_SINK@", "5%+"
                ])

                result = self._run([
                    "wpctl", "get-volume",
                    "@DEFAULT_AUDIO_SINK@"
                ])  

                if "[MUTED]" in result.stdout:
                    self._run([
                        "wpctl", "set-mute",
                        "@DEFAULT_AUDIO_SINK@", "0"
                    ])

                return

            commands = {
                "down": ["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "5%-"],
                "mute": ["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"]
            }

            return self._run(commands[operation])

        if pactl:
            commands = {
                "up": ["pactl", "set-sink-volume", "@DEFAULT_SINK@", "+5%"],
                "down": ["pactl", "set-sink-volume", "@DEFAULT_SINK@", "-5%"],
                "mute": ["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"]
            }

            return self._run(commands[operation])

        raise RuntimeError(
            "No se encontró wpctl ni pactl para controlar el volumen."
        )

    def _mac_volume(self, operation):

        scripts = {
            "up": 'set volume output volume (output volume of (get volume settings) + 5)',
            "down": 'set volume output volume (output volume of (get volume settings) - 5)',
            "mute": 'set volume output muted (not (output muted of (get volume settings)))'
        }

        return self._run([
            "osascript",
            "-e",
            scripts[operation]
        ])

    def _windows_media_key(self, key):

        import ctypes

        user32 = ctypes.windll.user32

        user32.keybd_event(key, 0, 0, 0)
        user32.keybd_event(key, 0, 2, 0)

    # =====================================================
    # BRILLO DE PANTALLA
    # =====================================================

    def brightness_up(self):

        if self.system == "linux":
            self._require_command("brightnessctl")
            return self._run(["brightnessctl", "set", "+5%"])

        elif self.system == "windows":
            return self._windows_set_brightness_step(5)

        elif self.system == "macos":
            return self._mac_set_brightness_step(5)

        raise RuntimeError("Sistema operativo no compatible.")

    def brightness_down(self):

        if self.system == "linux":
            self._require_command("brightnessctl")
            return self._run(["brightnessctl", "set", "5%-"])

        elif self.system == "windows":
            return self._windows_set_brightness_step(-5)

        elif self.system == "macos":
            return self._mac_set_brightness_step(-5)

        raise RuntimeError("Sistema operativo no compatible.")

    def set_brightness(self, action):

        value = action["brightness"]

        if self.system == "linux":
            self._require_command("brightnessctl")
            return self._run([
                "brightnessctl",
                "set",
                f"{value}%"
            ])

        elif self.system == "windows":
            return self._windows_set_brightness(value)

        elif self.system == "macos":
            return self._mac_set_brightness(value)

        raise RuntimeError("Sistema operativo no compatible.")

    def _windows_set_brightness(self, value):

        script = (
            "$m = Get-CimInstance -Namespace root/WMI "
            "-ClassName WmiMonitorBrightnessMethods; "
            "if (-not $m) { throw 'Control de brillo no disponible' }; "
            f"$m | ForEach-Object {{ Invoke-CimMethod "
            "-InputObject $_ -MethodName WmiSetBrightness "
            f"-Arguments @{{Timeout=1; Brightness={int(value)}}} }}"
        )

        return self._run([
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            script
        ])

    def _windows_set_brightness_step(self, amount):

        script = (
            "$m = Get-CimInstance -Namespace root/WMI "
            "-ClassName WmiMonitorBrightnessMethods; "
            "$b = Get-CimInstance -Namespace root/WMI "
            "-ClassName WmiMonitorBrightness; "
            "if (-not $m -or -not $b) { throw 'Control de brillo no disponible' }; "
            f"$v = [Math]::Max(0, [Math]::Min(100, "
            f"$b.CurrentBrightness + ({amount}))); "
            "$m | ForEach-Object { Invoke-CimMethod "
            "-InputObject $_ -MethodName WmiSetBrightness "
            "-Arguments @{Timeout=1; Brightness=$v} }"
        )

        return self._run([
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            script
        ])

    def _mac_set_brightness(self, value):

        self._require_command("brightness")

        return self._run([
            "brightness",
            str(value / 100)
        ])

    def _mac_set_brightness_step(self, amount):

        command = self._require_command("brightness")

        result = self._run([command, "-l"])

        match = re.search(
            r"brightness\s+([0-9.]+)",
            result.stdout
        )

        if not match:
            raise RuntimeError(
                "No se pudo obtener el brillo actual de la pantalla."
            )

        current = float(match.group(1))
        new_value = max(0, min(1, current + amount / 100))

        return self._run([
            command,
            str(new_value)
        ])

    # =====================================================
    # ILUMINACIÓN DEL TECLADO
    # =====================================================

    def keyboard_light_up(self):

        if self.system == "linux":
            return self._linux_keyboard_light("up")

        elif self.system == "macos":
            return self._mac_keyboard_light("up")

        raise RuntimeError(
            "El control de iluminación del teclado no está disponible "
            "de forma genérica en este sistema."
        )

    def keyboard_light_down(self):

        if self.system == "linux":
            return self._linux_keyboard_light("down")

        elif self.system == "macos":
            return self._mac_keyboard_light("down")

        raise RuntimeError(
            "El control de iluminación del teclado no está disponible "
            "de forma genérica en este sistema."
        )

    def keyboard_light_toggle(self):

        if self.system == "linux":
            return self._linux_keyboard_light("toggle")

        raise RuntimeError(
            "No existe un método genérico para alternar la iluminación "
            "del teclado en este sistema."
        )

    def set_keyboard_light(self, action):

        value = action["level"]

        if self.system == "linux":
            return self._linux_keyboard_light("set", value)

        raise RuntimeError(
            "No existe un método genérico para establecer el nivel "
            "de iluminación del teclado en este sistema."
        )

    def _linux_keyboard_light(self, operation, value=None):

        devices = glob.glob(
            "/sys/class/leds/*kbd_backlight*/brightness"
        )

        if not devices:
            raise RuntimeError(
                "No se encontró un dispositivo de iluminación de teclado."
            )

        brightness_path = Path(devices[0])
        max_path = brightness_path.parent / "max_brightness"

        try:
            current = int(brightness_path.read_text().strip())
            maximum = int(max_path.read_text().strip())

            if maximum <= 0:
                raise RuntimeError("Nivel máximo de iluminación inválido.")

            if operation == "up":
                new_value = min(maximum, current + 1)

            elif operation == "down":
                new_value = max(0, current - 1)

            elif operation == "toggle":
                new_value = 0 if current > 0 else maximum

            elif operation == "set":
                new_value = round(maximum * value / 100)

            else:
                raise ValueError("Operación de iluminación desconocida.")

            brightness_path.write_text(str(new_value))

        except PermissionError:
            raise RuntimeError(
                "No hay permisos para modificar la iluminación del teclado."
            )

        except OSError as error:
            raise RuntimeError(
                f"No se pudo modificar la iluminación del teclado: {error}"
            )

    def _mac_keyboard_light(self, operation):

        key_codes = {
            "up": 144,
            "down": 145
        }

        return self._run([
            "osascript",
            "-e",
            f'tell application "System Events" to key code {key_codes[operation]}'
        ])

    # =====================================================
    # MULTIMEDIA
    # =====================================================

    def media_play_pause(self):

        if self.system == "windows":
            return self._windows_media_key(0xB3)

        elif self.system == "linux":
            return self._linux_media("play-pause")

        elif self.system == "macos":
            return self._mac_media("playpause")

        raise RuntimeError("Sistema operativo no compatible.")

    def media_next(self):

        if self.system == "windows":
            return self._windows_media_key(0xB0)

        elif self.system == "linux":
            return self._linux_media("next")

        elif self.system == "macos":
            return self._mac_media("next track")

        raise RuntimeError("Sistema operativo no compatible.")

    def media_previous(self):

        if self.system == "windows":
            return self._windows_media_key(0xB1)

        elif self.system == "linux":
            return self._linux_media("previous")

        elif self.system == "macos":
            return self._mac_media("previous track")

        raise RuntimeError("Sistema operativo no compatible.")

    def media_stop(self):

        if self.system == "windows":
            return self._windows_media_key(0xB2)

        elif self.system == "linux":
            return self._linux_media("stop")

        elif self.system == "macos":
            return self._mac_media("stop")

        raise RuntimeError("Sistema operativo no compatible.")

    def _linux_media(self, operation):

        self._require_command("playerctl")
        return self._run(["playerctl", operation])

    def _mac_media(self, operation):

        return self._run([
            "osascript",
            "-e",
            f'tell application "Music" to {operation}'
        ])

    # =====================================================
    # ATAJOS DE TECLADO WINDOWS
    # =====================================================

    def _windows_shortcut(self, *keys):

        import ctypes

        user32 = ctypes.windll.user32

        for key in keys:
            user32.keybd_event(key, 0, 0, 0)

        for key in reversed(keys):
            user32.keybd_event(key, 0, 2, 0)

    # =====================================================
    # LANZADOR DE APLICACIONES
    # =====================================================

    def open_app_launcher(self):

        if self.system == "windows":
            return self._windows_shortcut(0x5B)

        elif self.system == "linux":
            desktop = os.environ.get(
                "XDG_CURRENT_DESKTOP", ""
            ).lower()

            if "gnome" in desktop:
                return self._linux_shortcut("super+a")

            return self._linux_shortcut("super")

        elif self.system == "macos":
            return self._run(["open", "-a", "Launchpad"])

        raise RuntimeError("Sistema operativo no compatible.")

    # =====================================================
    # MOSTRAR ESCRITORIO
    # =====================================================

    def show_desktop(self):

        if self.system == "windows":
            return self._windows_shortcut(0x5B, 0x44)

        elif self.system == "linux":
            return self._linux_shortcut("super+d")

        elif self.system == "macos":
            return self._run([
                "osascript",
                "-e",
                'tell application "System Events" to key code 103'
            ])

        raise RuntimeError("Sistema operativo no compatible.")

    # =====================================================
    # VISTA DE TAREAS / ACTIVIDADES
    # =====================================================

    def show_task_view(self):

        if self.system == "windows":
            return self._windows_shortcut(0x5B, 0x09)

        elif self.system == "linux":
            return self._linux_shortcut("super")

        elif self.system == "macos":
            return self._run([
                "osascript",
                "-e",
                'tell application "System Events" to key code 126 using control down'
            ])

        raise RuntimeError("Sistema operativo no compatible.")

    # =====================================================
    # CAMBIAR ENTRE VENTANAS
    # =====================================================

    def switch_window(self):

        if self.system == "windows":
            return self._windows_shortcut(0x12, 0x09)

        elif self.system == "linux":
            return self._linux_shortcut("alt+Tab")

        elif self.system == "macos":
            return self._run([
                "osascript",
                "-e",
                'tell application "System Events" to keystroke tab using command down'
            ])

        raise RuntimeError("Sistema operativo no compatible.")

    # =====================================================
    # ESCRITORIOS VIRTUALES
    # =====================================================

    def next_virtual_desktop(self):

        if self.system == "windows":
            return self._windows_shortcut(0x5B, 0x11, 0x27)

        elif self.system == "linux":
            return self._linux_shortcut("ctrl+alt+Right")

        elif self.system == "macos":
            return self._run([
                "osascript",
                "-e",
                'tell application "System Events" to key code 124 using control down'
            ])

        raise RuntimeError("Sistema operativo no compatible.")

    def previous_virtual_desktop(self):

        if self.system == "windows":
            return self._windows_shortcut(0x5B, 0x11, 0x25)

        elif self.system == "linux":
            return self._linux_shortcut("ctrl+alt+Left")

        elif self.system == "macos":
            return self._run([
                "osascript",
                "-e",
                'tell application "System Events" to key code 123 using control down'
            ])

        raise RuntimeError("Sistema operativo no compatible.")

    def _linux_shortcut(self, shortcut):

        session_type = os.environ.get(
            "XDG_SESSION_TYPE", ""
        ).lower()

        if session_type == "wayland":
            raise RuntimeError(
                "Los atajos configurados con xdotool no funcionan "
                "en Wayland. Se necesita una implementación específica."
            )

        self._require_command("xdotool")
        return self._run(["xdotool", "key", shortcut])

    # =====================================================
    # EXPLORADOR DE ARCHIVOS
    # =====================================================

    def open_file_manager(self):

        if self.system == "windows":
            return self._run(["explorer.exe"])

        elif self.system == "linux":
            return self._run([
                "xdg-open",
                str(Path.home())
            ])

        elif self.system == "macos":
            return self._run(["open", "-a", "Finder"])

        raise RuntimeError("Sistema operativo no compatible.")

    # =====================================================
    # CONFIGURACIÓN DEL SISTEMA
    # =====================================================

    def open_system_settings(self):

        if self.system == "windows":
            return self._run([
                "powershell.exe",
                "-NoProfile",
                "-Command",
                "Start-Process ms-settings:"
            ])

        elif self.system == "linux":

            desktop = os.environ.get(
                "XDG_CURRENT_DESKTOP", ""
            ).lower()

            if "gnome" in desktop:
                return self._run(["gnome-control-center"])

            if "kde" in desktop or "plasma" in desktop:
                return self._run(["systemsettings"])

            if "xfce" in desktop:
                return self._run(["xfce4-settings-manager"])

            if "mate" in desktop:
                return self._run(["mate-control-center"])

            raise RuntimeError(
                "No se reconoció el entorno de escritorio de Linux."
            )

        elif self.system == "macos":
            return self._run([
                "open",
                "-a",
                "System Settings"
            ])

        raise RuntimeError("Sistema operativo no compatible.")

     # =====================================================
    # APLICACIONES, ARCHIVOS Y PÁGINAS WEB
    # =====================================================

    def open_application(self, action):

        application = action.get("application")

        if not isinstance(application, str) or not application.strip():
            raise ValueError("No se especificó una aplicación.")

        if self.system == "windows":

            application = os.path.expandvars(application)

            if Path(application).exists():
                subprocess.Popen([application])
            else:
                executable = shutil.which(application)

                if not executable:
                    raise RuntimeError(
                        f"No se encontró la aplicación: {application}"
                    )

                subprocess.Popen([executable])

        elif self.system == "linux":
            subprocess.Popen([application])

        elif self.system == "macos":
            return self._run(["open", "-a", application])

        else:
            raise RuntimeError("Sistema operativo no compatible.")

    def open_path(self, action):

        path = action.get("path")

        if not isinstance(path, str) or not path.strip():
            raise ValueError("No se especificó una ruta.")

        path = Path(path).expanduser()

        if not path.exists():
            raise FileNotFoundError(f"No existe la ruta: {path}")

        if self.system == "windows":
            os.startfile(str(path))

        elif self.system == "linux":
            return self._run(["xdg-open", str(path)])

        elif self.system == "macos":
            return self._run(["open", str(path)])

        else:
            raise RuntimeError("Sistema operativo no compatible.")

    def open_url(self, action):

        import webbrowser
        from urllib.parse import urlparse

        url = action.get("url")

        if not isinstance(url, str) or not url.strip():
            raise ValueError("No se especificó una URL.")

        parsed_url = urlparse(url)

        if parsed_url.scheme not in ("http", "https") or not parsed_url.netloc:
            raise ValueError("La URL debe comenzar con http:// o https://.")

        if not webbrowser.open(url):
            raise RuntimeError("No se pudo abrir la página web.")