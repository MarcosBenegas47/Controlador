import json
import sys
from pathlib import Path
import subprocess
from PyQt6 import QtCore, QtGui, QtWidgets, uic
from gui.action_catalog import ACTIONS
from gui.obs_connection_dialog import OBSConnectionDialog
from runtime.obs_manager import OBSManager
from gui.system_action_catalog import SYSTEM_ACTIONS
BASE_DIR = Path(__file__).resolve().parent
GUI_DIR = BASE_DIR / "gui"
ICONS_DIR = BASE_DIR / "iconos"
BOTONES_JSON_PATH = BASE_DIR/ "config" / "buttons.json"
RUNTIME_PATH = BASE_DIR / "runtime" / "main.py"
# --- Tamaños configurables desde código ---
ANCHO_VENTANA = 1150
ALTO_VENTANA = 680
ANCHO_MIN_VENTANA = 820
ALTO_MIN_VENTANA = 480
ANCHO_MIN_PANEL_ARBOL = 240

TAM_BOTON_GRID2 = (72, 72)
TAM_BOTON_GENERAL = (95, 95)
TAM_ICONO_ARBOL = (22, 22)
# ----------------------------------------



def resolver_icono(icono_nombre: str) -> Path | None:
    if not icono_nombre:
        return None
    ruta = Path(icono_nombre)
    for candidata in (
        ICONS_DIR / ruta.name,
        ICONS_DIR / ruta,
        GUI_DIR / ruta,
        BASE_DIR / ruta,
    ):
        if candidata.exists() and candidata.is_file():
            return candidata
    return None


class VentanaControl(QtWidgets.QDialog):
    def __init__(self):
        super().__init__()
        ui_path = GUI_DIR / "main_window.ui"
        uic.loadUi(str(ui_path), self)

        self.obs_manager = None
        self.obs_conectado = False

        self.escenas_obs = []
        self.fuentes_obs = {}
        self.entradas_audio_obs = []

        self.acciones_por_boton = {}

        self.crear_arbol_acciones()
        self.cargar_arbol_obs()
        self.cargar_arbol_sistema()
        self.configurar_botones()
        self.conectar_boton_guardar()
        self.cargar_botones_guardados()
        self.iniciar_runtime()

        b = self.findChild(QtWidgets.QWidget, "boton1")
        print("boton1:", type(b), "acceptDrops:", b.acceptDrops() if b else None)
        self.resize(ANCHO_VENTANA, ALTO_VENTANA)
        self.setMinimumSize(820, 480)

        panel_izq = getattr(self, "frame", None) or self.listWidget.parentWidget()
        if isinstance(panel_izq, QtWidgets.QWidget):
            panel_izq.setMinimumWidth(ANCHO_MIN_PANEL_ARBOL)

    def conectar_boton_guardar(self):
        btn_guardar = getattr(self, "pushGuadar", None)
        if isinstance(btn_guardar, QtWidgets.QAbstractButton):
            btn_guardar.clicked.connect(lambda: self.guardar_botones(True))

    def _ajustar_geometria_arbol(self):
        if not hasattr(self, "treeAcciones"):
            return
        parent = self.treeAcciones.parentWidget()
        if not parent:
            return
        if parent.layout() is None:
            rect = parent.rect()
            self.treeAcciones.setGeometry(
                0,
                0,
                max(rect.width(), self.listWidget.width()),
                max(rect.height(), self.listWidget.height()),
            )
    def _configurar_tamano_ventana(self):
        self.resize(ANCHO_VENTANA, ALTO_VENTANA)
        self.setMinimumSize(ANCHO_MIN_VENTANA, ALTO_MIN_VENTANA)

        panel_izq = getattr(self, "frame", None) or self.listWidget.parentWidget()
        if isinstance(panel_izq, QtWidgets.QWidget):
            panel_izq.setMinimumWidth(ANCHO_MIN_PANEL_ARBOL)
    def _obtener_id_boton(self, btn, indice_fallback: int) -> str:
        nombre = btn.objectName() or ""
        digitos = ""
        for ch in reversed(nombre):
            if ch.isdigit():
                digitos = ch + digitos
            else:
                break
        if digitos:
            return str(int(digitos))
        return str(indice_fallback)

   
    def guardar_botones(self, mostrar_aviso=True):
        botones_exportar = {}

        claves_ordenadas = sorted(
            self.acciones_por_boton.keys(),
            key=lambda k: (0, int(k)) if str(k).isdigit() else (1, str(k)),
        )

        for btn_id in claves_ordenadas:
            cfg = self.acciones_por_boton[btn_id]
            if not cfg or not cfg.get("type"):
                continue

            entry = {"type": cfg["type"]}
            for clave, valor in cfg.items():
                if clave not in ("type", "_label", "_icon") and valor is not None:
                    entry[clave] = valor

            botones_exportar[str(btn_id)] = entry

        payload = {"buttons": botones_exportar}

        temp_path = BOTONES_JSON_PATH.with_suffix(".tmp")

        try:
            # Crear la carpeta si todavía no existe
            BOTONES_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)

            # Escribir primero en un archivo temporal
            with temp_path.open("w", encoding="utf-8") as file:
                json.dump(
                    payload,
                    file,
                    indent=4,
                    ensure_ascii=False,
                )
                file.flush()

                # Asegurar que los datos se escribieron en disco
                import os
                os.fsync(file.fileno())

            # Reemplazar el archivo original de forma atómica
            temp_path.replace(BOTONES_JSON_PATH)

            if mostrar_aviso:
                QtWidgets.QMessageBox.information(
                    self,
                    "Guardado",
                    f"Se guardó la configuración en {BOTONES_JSON_PATH.name}.",
                )

        except Exception as error:
            # Limpiar el temporal si ocurrió un error
            if temp_path.exists():
                temp_path.unlink()

            QtWidgets.QMessageBox.critical(
                self,
                "Error al guardar",
                f"No se pudo guardar el archivo:\n{error}",
            )


    def cargar_botones_guardados(self):
        if not BOTONES_JSON_PATH.exists():
            return

        try:
            data = json.loads(BOTONES_JSON_PATH.read_text(encoding="utf-8"))
        except Exception:
            return

        botones_json = data.get("buttons", {})
        if not isinstance(botones_json, dict):
            return

        botones_por_id = {
            str(btn.property("button_id")): btn
            for btn in self.findChildren(QtWidgets.QToolButton)
            if btn.property("button_id") is not None
        }

        for btn_id, cfg in botones_json.items():
            btn_id_str = str(btn_id)
            if not isinstance(cfg, dict) or not cfg.get("type"):
                continue

            tipo = cfg["type"]
            datos_guardados = {"type": tipo}
            for k, v in cfg.items():
                if k != "type":
                    datos_guardados[k] = v

            if tipo == "set_scene":
                label = datos_guardados.get("scene", "Cambiar escena")
                icono_nombre = "scene.png"
            elif tipo == "toggle_source":
                label = datos_guardados.get("source", "Mostrar / Ocultar fuente")
                icono_nombre = "imagenB.png"
            else:
                label = tipo
                icono_nombre = ""

            self.acciones_por_boton[btn_id_str] = {
                **datos_guardados,
                "_label": label,
                "_icon": icono_nombre,
            }

            btn = botones_por_id.get(btn_id_str)
            if btn:
                btn.setText(label)
                btn.setToolTip(label)
                icon_path = resolver_icono(icono_nombre)
                if icon_path:
                    tam = 38 if btn.width() < 85 else 48
                    btn.setIcon(QtGui.QIcon(str(icon_path)))
                    btn.setIconSize(QtCore.QSize(tam, tam))

    # def crear_arbol_acciones(self):
    #     self.treeAcciones = QtWidgets.QTreeWidget(self.listWidget.parent())
    #     self.treeAcciones.setGeometry(self.listWidget.geometry())
    #     self.treeAcciones.setHeaderHidden(True)
    #     self.treeAcciones.setIconSize(QtCore.QSize(20, 20))
    #     self.treeAcciones.setDragEnabled(True)
    #     self.treeAcciones.setDragDropOverwriteMode(False)
    #     self.treeAcciones.setDefaultDropAction(QtCore.Qt.DropAction.CopyAction)
    #     self.treeAcciones.setDragDropMode(
    #         QtWidgets.QAbstractItemView.DragDropMode.DragOnly
    #     )
    #     self.treeAcciones.setStyleSheet(
    #         "color: white; background-color: rgb(56, 58, 64);"
    #     )
    #     self.listWidget.hide()
    #     self.treeAcciones.itemClicked.connect(self.seleccionar_elemento_arbol)
    #     self.treeAcciones.show()
    #     self.treeAcciones.raise_()
    # 
    def crear_arbol_acciones(self):
        parent = self.listWidget.parentWidget()
        self.treeAcciones = QtWidgets.QTreeWidget(parent)
        self.treeAcciones.setHeaderHidden(True)
        self.treeAcciones.setIconSize(QtCore.QSize(*TAM_ICONO_ARBOL))
        self.treeAcciones.setIndentation(15)
        self.treeAcciones.setAnimated(True)
        self.treeAcciones.setUniformRowHeights(True)
        self.treeAcciones.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
        self.treeAcciones.setDragEnabled(True)
        self.treeAcciones.setDragDropOverwriteMode(False)
        self.treeAcciones.setDefaultDropAction(QtCore.Qt.DropAction.CopyAction)
        self.treeAcciones.setDragDropMode(
            QtWidgets.QAbstractItemView.DragDropMode.DragOnly
        )
        self.treeAcciones.setHorizontalScrollBarPolicy(
            QtCore.Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        self.treeAcciones.setVerticalScrollBarPolicy(
            QtCore.Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        self.treeAcciones.setStyleSheet("""
            QTreeWidget {
                background-color: #202022;
                color: #c2c2c6;
                border: none;
                font-family: "Segoe UI", "Inter", "Noto Sans", sans-serif;
                font-size: 13px;
                outline: none;
            }
            QTreeWidget::item {
                padding-top: 9px;
                padding-bottom: 9px;
                padding-left: 6px   ;
                padding-right: 8px;
                border: none;
                border-radius: 4px;
            }
            QTreeWidget::item:hover {
                background-color: #2c2d30;
                color: #f0f0f2;
            }
            QTreeWidget::item:selected {
                background-color: #34363b;
                color: #ffffff;
            }
        """)

        layout = parent.layout() if parent else None
        if layout is None and parent is not None:
            layout = QtWidgets.QVBoxLayout(parent)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(0)

        if isinstance(layout, QtWidgets.QGridLayout):
            idx = layout.indexOf(self.listWidget)
            if idx != -1:
                r, c, rs, cs = layout.getItemPosition(idx)
                layout.addWidget(self.treeAcciones, r, c, rs, cs)
            else:
                layout.addWidget(self.treeAcciones)
        elif isinstance(layout, QtWidgets.QBoxLayout):
            idx = layout.indexOf(self.listWidget)
            if idx != -1:
                layout.insertWidget(idx, self.treeAcciones)
            else:
                layout.addWidget(self.treeAcciones)

        self.listWidget.hide()
        self.treeAcciones.itemClicked.connect(self.seleccionar_elemento_arbol)
        self.treeAcciones.show()
        self.treeAcciones.raise_()
    def conectar_obs(self):
        dialog = OBSConnectionDialog(self)
        if dialog.exec() != QtWidgets.QDialog.DialogCode.Accepted:
            return

        datos = dialog.get_connection_data()

        try:
            self.obs_manager = OBSManager(
                datos["host"],
                datos["port"],
                datos["password"],
            )

            if not self.obs_manager.connect():
                self.obs_manager = None
                self.obs_conectado = False
                self.cargar_arbol_obs()
                QtWidgets.QMessageBox.critical(
                    self,
                    "Error de conexión",
                    "No se pudo conectar con OBS.\n"
                    "Verificá el host, puerto y contraseña.",
                )
                return

            self.escenas_obs = self.obs_manager.get_scenes()
            self.entradas_audio_obs = self.obs_manager.get_audio_inputs()
            self.fuentes_obs = {
                nombre_escena: self.obs_manager.get_sources(nombre_escena)
                for nombre_escena in self.escenas_obs
            }
            self.obs_conectado = True
            self.cargar_funcionalidades_obs()
            QtWidgets.QMessageBox.information(
                self,
                "OBS conectado",
                "La conexión con OBS se realizó correctamente.",
            )

        except Exception as error:
            self.obs_conectado = False
            self.obs_manager = None
            self.cargar_arbol_obs()
            QtWidgets.QMessageBox.critical(
                self,
                "Error de conexión",
                f"No se pudo conectar con OBS:\n{error}",
            )
    def cargar_arbol_sistema(self):

        raiz_sistema = QtWidgets.QTreeWidgetItem(["Sistema"])

        raiz_sistema.setData(
            0,
            QtCore.Qt.ItemDataRole.UserRole,
            "system_root"
        )

        raiz_sistema.setFlags(
            QtCore.Qt.ItemFlag.ItemIsEnabled
            | QtCore.Qt.ItemFlag.ItemIsSelectable
        )

        self.treeAcciones.addTopLevelItem(raiz_sistema)

        for categoria, acciones in SYSTEM_ACTIONS.items():

            categoria_item = QtWidgets.QTreeWidgetItem([categoria])

            categoria_item.setData(
                0,
                QtCore.Qt.ItemDataRole.UserRole,
                "categoria"
            )

            categoria_item.setFlags(
                QtCore.Qt.ItemFlag.ItemIsEnabled
                | QtCore.Qt.ItemFlag.ItemIsSelectable
            )

            raiz_sistema.addChild(categoria_item)

            for accion in acciones:

                item = QtWidgets.QTreeWidgetItem([accion["name"]])

                item.setData(
                    0,
                    QtCore.Qt.ItemDataRole.UserRole,
                    accion["type"]
                )

                item.setData(
                    0,
                    QtCore.Qt.ItemDataRole.UserRole + 1,
                    ""
                )

                item.setData(
                    0,
                    QtCore.Qt.ItemDataRole.UserRole + 2,
                    {}
                )

                item.setFlags(
                    QtCore.Qt.ItemFlag.ItemIsEnabled
                    | QtCore.Qt.ItemFlag.ItemIsSelectable
                    | QtCore.Qt.ItemFlag.ItemIsDragEnabled
                )

                categoria_item.addChild(item)

            categoria_item.setExpanded(False)

        raiz_sistema.setExpanded(False)
    def cargar_arbol_obs(self):
        self.treeAcciones.clear()

        raiz_obs = QtWidgets.QTreeWidgetItem(["OBS"])
        obs_icon = resolver_icono("obs.png")
        if obs_icon:
            raiz_obs.setIcon(0, QtGui.QIcon(str(obs_icon)))

        raiz_obs.setData(0, QtCore.Qt.ItemDataRole.UserRole, "obs_root")
        raiz_obs.setFlags(
            QtCore.Qt.ItemFlag.ItemIsEnabled | QtCore.Qt.ItemFlag.ItemIsSelectable
        )
        self.treeAcciones.addTopLevelItem(raiz_obs)
        raiz_obs.setExpanded(False)

        if self.obs_conectado:
            self.cargar_funcionalidades_obs(raiz_obs)
            self.cargar_arbol_sistema()

    def cargar_funcionalidades_obs(self, raiz_obs=None):
        if not self.obs_conectado:
            return

        if raiz_obs is None:
            for i in range(self.treeAcciones.topLevelItemCount()):
                item = self.treeAcciones.topLevelItem(i)
                if item.data(0, QtCore.Qt.ItemDataRole.UserRole) == "obs_root":
                    raiz_obs = item
                    break

        if raiz_obs is None:
            return

        raiz_obs.takeChildren()
        raiz_obs.setExpanded(True)

        for categoria, acciones in ACTIONS.items():
            categoria_item = QtWidgets.QTreeWidgetItem([categoria])
            categoria_item.setData(0, QtCore.Qt.ItemDataRole.UserRole, "categoria")
            categoria_item.setFlags(
                QtCore.Qt.ItemFlag.ItemIsEnabled | QtCore.Qt.ItemFlag.ItemIsSelectable
            )
            raiz_obs.addChild(categoria_item)

            for accion in acciones:
                item = QtWidgets.QTreeWidgetItem([accion["name"]])
                item.setData(0, QtCore.Qt.ItemDataRole.UserRole, accion["type"])
                item.setData(
                    0, QtCore.Qt.ItemDataRole.UserRole + 1, accion.get("icon", "")
                )
                item.setData(
                    0, QtCore.Qt.ItemDataRole.UserRole + 2, accion.get("requires", [])
                )

                icon_path = resolver_icono(accion.get("icon", ""))
                if icon_path:
                    item.setIcon(0, QtGui.QIcon(str(icon_path)))

                item.setFlags(
                    QtCore.Qt.ItemFlag.ItemIsEnabled
                    | QtCore.Qt.ItemFlag.ItemIsSelectable
                    | QtCore.Qt.ItemFlag.ItemIsDragEnabled
                )
                categoria_item.addChild(item)

            categoria_item.setExpanded(False)

        sec_escenas = QtWidgets.QTreeWidgetItem(["Escenas activas"])
        sec_escenas.setData(0, QtCore.Qt.ItemDataRole.UserRole, "categoria")
        sec_escenas.setFlags(
            QtCore.Qt.ItemFlag.ItemIsEnabled | QtCore.Qt.ItemFlag.ItemIsSelectable
        )
        raiz_obs.addChild(sec_escenas)

        icono_escena = resolver_icono("scene.png")
        for nombre_escena in self.escenas_obs:
            item_escena = QtWidgets.QTreeWidgetItem([nombre_escena])
            item_escena.setData(0, QtCore.Qt.ItemDataRole.UserRole, "set_scene")
            item_escena.setData(0, QtCore.Qt.ItemDataRole.UserRole + 1, "scene.png")
            item_escena.setData(
                0,
                QtCore.Qt.ItemDataRole.UserRole + 2,
                {"scene": nombre_escena},
            )
            if icono_escena:
                item_escena.setIcon(0, QtGui.QIcon(str(icono_escena)))
            item_escena.setFlags(
                QtCore.Qt.ItemFlag.ItemIsEnabled
                | QtCore.Qt.ItemFlag.ItemIsSelectable
                | QtCore.Qt.ItemFlag.ItemIsDragEnabled
            )
            sec_escenas.addChild(item_escena)

        sec_escenas.setExpanded(False)

        sec_fuentes = QtWidgets.QTreeWidgetItem(["Fuentes por escena"])
        sec_fuentes.setData(0, QtCore.Qt.ItemDataRole.UserRole, "categoria")
        sec_fuentes.setFlags(
            QtCore.Qt.ItemFlag.ItemIsEnabled | QtCore.Qt.ItemFlag.ItemIsSelectable
        )
        raiz_obs.addChild(sec_fuentes)

        icono_fuente = resolver_icono("imagenB.png")
        for nombre_escena, fuentes in self.fuentes_obs.items():
            grupo_escena = QtWidgets.QTreeWidgetItem([nombre_escena])
            grupo_escena.setData(0, QtCore.Qt.ItemDataRole.UserRole, "categoria")
            grupo_escena.setFlags(
                QtCore.Qt.ItemFlag.ItemIsEnabled | QtCore.Qt.ItemFlag.ItemIsSelectable
            )
            sec_fuentes.addChild(grupo_escena)

            for fuente in fuentes:
                nombre_fuente = (
                    fuente.get("sourceName") or fuente.get("name") or str(fuente)
                    if isinstance(fuente, dict)
                    else str(fuente)
                )
                item_fuente = QtWidgets.QTreeWidgetItem([nombre_fuente])
                item_fuente.setData(0, QtCore.Qt.ItemDataRole.UserRole, "toggle_source")
                item_fuente.setData(0, QtCore.Qt.ItemDataRole.UserRole + 1, "imagenB.png")
                item_fuente.setData(
                    0,
                    QtCore.Qt.ItemDataRole.UserRole + 2,
                    {"scene": nombre_escena, "source": nombre_fuente},
                )
                if icono_fuente:
                    item_fuente.setIcon(0, QtGui.QIcon(str(icono_fuente)))
                item_fuente.setFlags(
                    QtCore.Qt.ItemFlag.ItemIsEnabled
                    | QtCore.Qt.ItemFlag.ItemIsSelectable
                    | QtCore.Qt.ItemFlag.ItemIsDragEnabled
                )
                grupo_escena.addChild(item_fuente)

            grupo_escena.setExpanded(False)

        sec_fuentes.setExpanded(False)

    def seleccionar_elemento_arbol(self, item, column):
        tipo = item.data(0, QtCore.Qt.ItemDataRole.UserRole)
        if tipo == "obs_root" and not self.obs_conectado:
            self.conectar_obs()

    def _preparar_tool_button(self, tool_btn: QtWidgets.QToolButton, fallback_id: int):
        if tool_btn.property("button_id") is None:
            tool_btn.setProperty("button_id", self._obtener_id_boton(tool_btn, fallback_id))
        tool_btn.setToolButtonStyle(
            QtCore.Qt.ToolButtonStyle.ToolButtonTextUnderIcon
        )
        tool_btn.setAcceptDrops(True)
        tool_btn.removeEventFilter(self)
        tool_btn.installEventFilter(self)
        try:
            tool_btn.clicked.disconnect()
        except TypeError:
            pass
        tool_btn.clicked.connect(
            lambda checked=False, b=tool_btn: self.ejecutar_boton(b)
        )

    def configurar_botones(self):
        excluir = {"pushGuadar", "pushCancelar"}

        for idx, btn in enumerate(list(self.findChildren(QtWidgets.QPushButton)), start=1):
            if btn.objectName() in excluir:
                continue

            parent = btn.parentWidget()
            layout = parent.layout() if parent else None
            btn_id = self._obtener_id_boton(btn, idx)

            tool_btn = QtWidgets.QToolButton(parent)
            tool_btn.setObjectName(btn.objectName())
            tool_btn.setProperty("button_id", btn_id)
            tool_btn.setText("")

            if isinstance(layout, QtWidgets.QGridLayout) and layout.objectName() == "gridLayout_2":
                tool_btn.setFixedSize(72, 72)
            else:
                tool_btn.setFixedSize(95, 95)

            self._preparar_tool_button(tool_btn, idx)

            if isinstance(layout, QtWidgets.QGridLayout):
                layout.setHorizontalSpacing(6)
                layout.setVerticalSpacing(6)
                idx_item = layout.indexOf(btn)
                if idx_item != -1:
                    row, col, row_span, col_span = layout.getItemPosition(idx_item)
                    layout.removeWidget(btn)
                    layout.addWidget(tool_btn, row, col, row_span, col_span)

            btn.deleteLater()

        for idx, tool_btn in enumerate(self.findChildren(QtWidgets.QToolButton), start=1):
            if tool_btn.objectName() in excluir:
                continue
            self._preparar_tool_button(tool_btn, idx)

    def eventFilter(self, obj, event):
        if event.type() in (QtCore.QEvent.Type.DragEnter, QtCore.QEvent.Type.Drop):
            print("eventFilter obj:", obj.objectName(), "type:", event.type())

        if isinstance(obj, QtWidgets.QToolButton):
            if event.type() == QtCore.QEvent.Type.DragEnter:
                if event.mimeData().hasFormat("application/x-qabstractitemmodeldatalist"):
                    event.acceptProposedAction()
                    return True

            elif event.type() == QtCore.QEvent.Type.Drop:
                selected = self.treeAcciones.selectedItems()
                item = selected[0] if selected else self.treeAcciones.currentItem()
                tipo = item.data(0, QtCore.Qt.ItemDataRole.UserRole) if item else None

                if item is None or item.parent() is None or tipo in ("obs_root", "categoria"):
                    event.ignore()
                    return True

                raiz = item

                while raiz.parent() is not None:
                    raiz = raiz.parent()

                es_accion_sistema = (
                    raiz.data(0, QtCore.Qt.ItemDataRole.UserRole) == "system_root"
                )
                if not es_accion_sistema and not self.obs_conectado:
                    QtWidgets.QMessageBox.warning(
                        self,
                        "OBS no conectado",
                        "Primero conectate a OBS (haciendo clic en OBS) para asignar acciones.",
                    )
                    event.ignore()
                    return True

                texto = item.text(0)
                icono_nombre = item.data(0, QtCore.Qt.ItemDataRole.UserRole + 1)
                requisitos = item.data(0, QtCore.Qt.ItemDataRole.UserRole + 2)

                obj.setText(texto)
                obj.setToolTip(texto)

                icon_path = resolver_icono(icono_nombre)
                if icon_path:
                    tam = 38 if obj.width() < 85 else 48
                    obj.setIcon(QtGui.QIcon(str(icon_path)))
                    obj.setIconSize(QtCore.QSize(tam, tam))

                btn_id = str(obj.property("button_id") or self._obtener_id_boton(obj, 0))
                nueva_accion = {
                    "type": tipo,
                    "_label": texto,
                    "_icon": icono_nombre,
                }
                if isinstance(requisitos, dict):
                    nueva_accion.update(requisitos)

                self.acciones_por_boton[btn_id] = nueva_accion
                print(f"Asignado '{tipo}' a {obj.objectName()} (ID {btn_id})")
                event.acceptProposedAction()
                return True

        return super().eventFilter(obj, event)

    def ejecutar_boton(self, btn):
        btn_id = str(btn.property("button_id") or "")
        accion = self.acciones_por_boton.get(btn_id)
        if accion:
            print(f"Ejecutar en OBS desde {btn.objectName()} (ID {btn_id}): {accion}")
        else:
            print(f"Clic en {btn.objectName()} (texto actual: {btn.text()})")
   
    def iniciar_runtime(self):

        if not RUNTIME_PATH.exists():
            QtWidgets.QMessageBox.warning(
                self,
                "Error",
                "No se encontró el archivo main.py del runtime."
            )
            return

        python_path = Path(sys.executable)

        # En Windows usamos pythonw.exe para evitar la consola.
        if sys.platform == "win32":
            python_path = python_path.with_name("pythonw.exe")

            if not python_path.exists():
                QtWidgets.QMessageBox.warning(
                    self,
                    "Error",
                    f"No se encontró el intérprete:\n{python_path}"
                )
                return

        log_path = BASE_DIR / "runtime" / "runtime.log"

        try:
            with open(log_path, "a", encoding="utf-8") as log_file:

                opciones = {}

                if sys.platform == "win32":
                    opciones["creationflags"] = subprocess.DETACHED_PROCESS

                elif sys.platform.startswith("linux"):
                    opciones["start_new_session"] = True

                subprocess.Popen(
                    [str(python_path), str(RUNTIME_PATH)],
                    cwd=str(BASE_DIR),
                    stdin=subprocess.DEVNULL,
                    stdout=log_file,
                    stderr=subprocess.STDOUT,
                    **opciones
                )
        except Exception as error:
            QtWidgets.QMessageBox.warning(
                self,
                "Error",
                f"No se pudo iniciar el runtime:\n{error}"
            )

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    ventana = VentanaControl()
    ventana.show()
    sys.exit(app.exec())