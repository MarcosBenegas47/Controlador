import json
from pathlib import Path
from PyQt6 import QtWidgets

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config"/ "obs_config.json"


class OBSConnectionDialog(QtWidgets.QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Conectar con OBS")
        self.setMinimumWidth(350)

        layout = QtWidgets.QVBoxLayout(self)

        layout.addWidget(
            QtWidgets.QLabel("Configuración de conexión con OBS")
        )

        form = QtWidgets.QFormLayout()

        self.host_input = QtWidgets.QLineEdit("127.0.0.1")

        self.port_input = QtWidgets.QLineEdit("4455")

        self.password_input = QtWidgets.QLineEdit()
        self.password_input.setEchoMode(
            QtWidgets.QLineEdit.EchoMode.Password
        )

        self.mostrar_pass_chk = QtWidgets.QCheckBox("Mostrar contraseña")
        self.mostrar_pass_chk.toggled.connect(self._alternar_password)

        form.addRow("Host:", self.host_input)
        form.addRow("Puerto:", self.port_input)
        form.addRow("Contraseña:", self.password_input)
        form.addRow("", self.mostrar_pass_chk)

        layout.addLayout(form)

        buttons = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.StandardButton.Ok
            | QtWidgets.QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.validar)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

        self._cargar_config()

    def _alternar_password(self, visible: bool):
        modo = (
            QtWidgets.QLineEdit.EchoMode.Normal
            if visible
            else QtWidgets.QLineEdit.EchoMode.Password
        )
        self.password_input.setEchoMode(modo)

    def _cargar_config(self):
        if not CONFIG_PATH.exists():
            return
        try:
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if "host" in data:
                self.host_input.setText(str(data["host"]))
            if "port" in data:
                self.port_input.setText(str(data["port"]))
            if "password" in data:
                self.password_input.setText(str(data["password"]))
        except Exception:
            pass

    def _guardar_config(self, datos: dict):
        try:
            CONFIG_PATH.write_text(
                json.dumps(datos, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass

    def validar(self):
        try:
            port = int(self.port_input.text())
            if not 1 <= port <= 65535:
                raise ValueError
        except ValueError:
            QtWidgets.QMessageBox.warning(
                self,
                "Puerto inválido",
                "Ingresá un puerto válido entre 1 y 65535."
            )
            return

        if not self.host_input.text().strip():
            QtWidgets.QMessageBox.warning(
                self,
                "Host inválido",
                "Ingresá una dirección de host."
            )
            return

        self._guardar_config(self.get_connection_data())
        self.accept()

    def get_connection_data(self):
        return {
            "host": self.host_input.text().strip(),
            "port": int(self.port_input.text()),
            "password": self.password_input.text()
        }