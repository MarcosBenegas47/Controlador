SYSTEM_ACTIONS = {
    "Sesión y energía": [
        {
            "name": "Apagar equipo",
            "type": "shutdown",
            "icon": "power.png",
            "requires": []
        },
        {
            "name": "Reiniciar equipo",
            "type": "restart",
            "icon": "restart.png",
            "requires": []
        },
        {
            "name": "Suspender",
            "type": "suspend",
            "icon": "suspend.png",
            "requires": []
        },
        {
            "name": "Bloquear pantalla",
            "type": "lock_screen",
            "icon": "lock.png",
            "requires": []
        },
        {
            "name": "Cerrar sesión",
            "type": "logout",
            "icon": "logout.png",
            "requires": []
        }
    ],

    "Volumen": [
        {
            "name": "Subir volumen",
            "type": "volume_up",
            "icon": "volume_up.png",
            "requires": []
        },
        {
            "name": "Bajar volumen",
            "type": "volume_down",
            "icon": "volume_down.png",
            "requires": []
        },
        {
            "name": "Silenciar / Activar sonido",
            "type": "volume_mute",
            "icon": "volume_mute.png",
            "requires": []
        }
    ],

    "Brillo": [
        {
            "name": "Aumentar brillo",
            "type": "brightness_up",
            "icon": "brightness_up.png",
            "requires": []
        },
        {
            "name": "Disminuir brillo",
            "type": "brightness_down",
            "icon": "brightness_down.png",
            "requires": []
        },
        {
            "name": "Establecer brillo",
            "type": "set_brightness",
            "icon": "brightness.png",
            "requires": ["brightness"]
        }
    ],

    "Iluminación del teclado": [
        {
            "name": "Aumentar iluminación",
            "type": "keyboard_light_up",
            "icon": "keyboard_light.png",
            "requires": []
        },
        {
            "name": "Disminuir iluminación",
            "type": "keyboard_light_down",
            "icon": "keyboard_light.png",
            "requires": []
        },
        {
            "name": "Alternar iluminación",
            "type": "keyboard_light_toggle",
            "icon": "keyboard_light.png",
            "requires": []
        },
        {
            "name": "Establecer iluminación",
            "type": "set_keyboard_light",
            "icon": "keyboard_light.png",
            "requires": ["level"]
        }
    ],

    "Multimedia": [
        {
            "name": "Reproducir / Pausar",
            "type": "media_play_pause",
            "icon": "media_play.png",
            "requires": []
        },
        {
            "name": "Siguiente pista",
            "type": "media_next",
            "icon": "media_next.png",
            "requires": []
        },
        {
            "name": "Pista anterior",
            "type": "media_previous",
            "icon": "media_previous.png",
            "requires": []
        },
        {
            "name": "Detener reproducción",
            "type": "media_stop",
            "icon": "media_stop.png",
            "requires": []
        }
    ],

    "Ventanas y escritorios": [
        {
            "name": "Cambiar ventana",
            "type": "switch_window",
            "icon": "windows.png",
            "requires": []
        },
        {
            "name": "Mostrar escritorio",
            "type": "show_desktop",
            "icon": "desktop.png",
            "requires": []
        },
        {
            "name": "Vista de tareas",
            "type": "show_task_view",
            "icon": "task_view.png",
            "requires": []
        },
        {
            "name": "Siguiente escritorio",
            "type": "next_virtual_desktop",
            "icon": "desktop.png",
            "requires": []
        },
        {
            "name": "Escritorio anterior",
            "type": "previous_virtual_desktop",
            "icon": "desktop.png",
            "requires": []
        }
    ],

    "Aplicaciones": [
        {
            "name": "Abrir lanzador de aplicaciones",
            "type": "open_app_launcher",
            "icon": "apps.png",
            "requires": []
        },
        {
            "name": "Abrir explorador de archivos",
            "type": "open_file_manager",
            "icon": "folder.png",
            "requires": []
        },
        {
            "name": "Abrir configuración del sistema",
            "type": "open_system_settings",
            "icon": "settings.png",
            "requires": []
        }
    ]
}