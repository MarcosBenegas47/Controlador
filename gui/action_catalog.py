
ACTIONS = {
    "Audio": [
        {
            "name": "Silenciar / Activar micrófono",
            "type": "toggle_mute",
            "icon": "microfono.png",
            "requires": ["input"]
        },
        {
            "name": "Establecer volumen",
            "type": "set_volume",
            "icon": "microfono.png",
            "requires": ["input", "volume"]
        }
    ],

    "Grabación": [
        {
            "name": "Iniciar / Detener grabación",
            "type": "toggle_recording",
            "icon": "rec.png",
            "requires": []
        },
        {
            "name": "Iniciar grabación",
            "type": "start_recording",
            "icon": "rec.png",
            "requires": []
        },
        {
            "name": "Detener grabación",
            "type": "stop_recording",
            "icon": "rec.png",
            "requires": []
        }
    ],

    "Transmisión": [
        {
            "name": "Iniciar / Detener transmisión",
            "type": "toggle_streaming",
            "icon": "live.png",
            "requires": []
        },
        {
            "name": "Iniciar transmisión",
            "type": "start_streaming",
            "icon": "live.png",
            "requires": []
        },
        {
            "name": "Detener transmisión",
            "type": "stop_streaming",
            "icon": "live.png",
            "requires": []
        }
    ]
}
