from __future__ import annotations

import os
import sys
from pathlib import Path

from PySide6 import QtCore, QtGui, QtWidgets

from litty.storage import LittyDB
from litty.secrets import SecretStore
from litty.session_view import SessionView
from litty.ssh_client import LittySSHClient


class LittyMainWindow(QtWidgets.QMainWindow):
    def __init__(self, db_path: str | None = None):
        super().__init__()
        self.db = LittyDB(db_path or os.path.join(os.path.expanduser("~"), ".litty", "litty.sqlite"))
        self.secret_store = SecretStore(os.path.join(os.path.expanduser("~"), ".litty", "secrets.json"))
        self.setWindowTitle("Litty")
        self.resize(1400, 900)
        self._build_ui()
        self._load_tree()

    def _build_ui(self) -> None:
        self.tree = QtWidgets.QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._show_tree_context_menu)
        self.tree.itemDoubleClicked.connect(self._open_connection)
        self.tree.itemSelectionChanged.connect(self._update_connection_form)

        self.workspace_tabs = QtWidgets.QTabWidget()
        self.workspace_tabs.setTabsClosable(True)
        self.workspace_tabs.tabCloseRequested.connect(self.workspace_tabs.removeTab)

        self.connection_form = QtWidgets.QGroupBox("Connection details")
        self.connection_form_layout = QtWidgets.QFormLayout(self.connection_form)
        self.host_input = QtWidgets.QLineEdit()
        self.port_input = QtWidgets.QSpinBox()
        self.port_input.setRange(1, 65535)
        self.port_input.setValue(22)
        self.username_input = QtWidgets.QLineEdit()
        self.auth_mode_input = QtWidgets.QComboBox()
        self.auth_mode_input.addItems(["password", "private_key", "private_key_passphrase"])
        self.remote_dir_input = QtWidgets.QLineEdit()
        self.secret_ref_input = QtWidgets.QLineEdit()
        self.save_connection_button = QtWidgets.QPushButton("Save connection")
        self.save_connection_button.clicked.connect(self._save_selected_connection)
        self.connection_form_layout.addRow("Host", self.host_input)
        self.connection_form_layout.addRow("Port", self.port_input)
        self.connection_form_layout.addRow("Username", self.username_input)
        self.connection_form_layout.addRow("Auth", self.auth_mode_input)
        self.connection_form_layout.addRow("Remote dir", self.remote_dir_input)
        self.connection_form_layout.addRow("Secret ref", self.secret_ref_input)
        self.connection_form_layout.addWidget(self.save_connection_button)

        self.log_view = QtWidgets.QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumHeight(180)

        left = QtWidgets.QWidget()
        left_layout = QtWidgets.QVBoxLayout(left)
        self.search_box = QtWidgets.QLineEdit()
        self.search_box.setPlaceholderText("Search connections...")
        self.search_box.textChanged.connect(self._filter_tree)
        left_layout.addWidget(self.search_box)
        left_layout.addWidget(self.tree)

        right = QtWidgets.QWidget()
        right_layout = QtWidgets.QVBoxLayout(right)
        right_layout.addWidget(self.connection_form)
        right_layout.addWidget(self.workspace_tabs, 1)

        splitter = QtWidgets.QSplitter(QtCore.Qt.Horizontal)
        splitter.addWidget(left)
        splitter.addWidget(right)

        main = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(main)
        layout.addWidget(splitter, 1)
        layout.addWidget(self.log_view)
        self.setCentralWidget(main)

        self._create_menu()

    def _create_menu(self) -> None:
        menu_bar = self.menuBar()
        file_menu = menu_bar.addMenu("File")
        add_folder_action = QtGui.QAction("Add Folder", self)
        add_folder_action.triggered.connect(self._add_folder)
        file_menu.addAction(add_folder_action)

        connection_menu = menu_bar.addMenu("Connection")
        add_connection_action = QtGui.QAction("Add Connection", self)
        add_connection_action.triggered.connect(self._add_connection)
        connection_menu.addAction(add_connection_action)

    def _load_tree(self) -> None:
        self.tree.clear()
        nodes = self.db.list_nodes()
        by_id = {node["id"]: node for node in nodes}
        node_items = {}
        for node in nodes:
            if node["parent_id"] is None:
                item = QtWidgets.QTreeWidgetItem([node["name"]])
                item.setData(0, QtCore.Qt.UserRole, node["id"])
                item.setExpanded(True)
                self.tree.addTopLevelItem(item)
                node_items[node["id"]] = item
            else:
                parent_item = node_items.get(node["parent_id"])
                if parent_item is None:
                    continue
                item = QtWidgets.QTreeWidgetItem([node["name"]])
                item.setData(0, QtCore.Qt.UserRole, node["id"])
                parent_item.addChild(item)
                node_items[node["id"]] = item

    def _filter_tree(self, text: str) -> None:
        for index in range(self.tree.topLevelItemCount()):
            self._apply_tree_filter(self.tree.topLevelItem(index), text.lower())

    def _apply_tree_filter(self, item: QtWidgets.QTreeWidgetItem, text: str) -> None:
        match = text in item.text(0).lower()
        child_visible = False
        for child_index in range(item.childCount()):
            child = item.child(child_index)
            child_visible = self._apply_tree_filter(child, text) or child_visible
        if text and not match and not child_visible:
            item.setHidden(True)
            return False
        item.setHidden(False)
        return match or child_visible

    def _show_tree_context_menu(self, pos: QtCore.QPoint) -> None:
        item = self.tree.itemAt(pos)
        if item is None:
            return
        menu = QtWidgets.QMenu(self)
        add_folder_action = menu.addAction("Add Folder")
        add_folder_action.triggered.connect(lambda: self._add_folder(item))
        add_connection_action = menu.addAction("Add Connection")
        add_connection_action.triggered.connect(lambda: self._add_connection(item))
        menu.exec(self.tree.viewport().mapToGlobal(pos))

    def _add_folder(self, parent_item: QtWidgets.QTreeWidgetItem | None = None) -> None:
        name, ok = QtWidgets.QInputDialog.getText(self, "Folder Name", "Enter folder name")
        if not ok or not name:
            return
        parent_id = None
        if isinstance(parent_item, QtWidgets.QTreeWidgetItem):
            parent_id = int(parent_item.data(0, QtCore.Qt.UserRole))
        self.db.add_node(name=name, node_type="folder", parent_id=parent_id)
        self._load_tree()

    def _add_connection(self, parent_item: QtWidgets.QTreeWidgetItem | None = None) -> None:
        name, ok = QtWidgets.QInputDialog.getText(self, "Connection Name", "Enter connection name")
        if not ok or not name:
            return
        parent_id = None
        if isinstance(parent_item, QtWidgets.QTreeWidgetItem):
            parent_id = int(parent_item.data(0, QtCore.Qt.UserRole))
        node_id = self.db.add_node(name=name, node_type="connection", parent_id=parent_id)
        self.db.add_connection(node_id=node_id, host="", username="")
        self._load_tree()

    def _update_connection_form(self) -> None:
        selected_items = self.tree.selectedItems()
        if not selected_items:
            return
        item = selected_items[0]
        node_id = int(item.data(0, QtCore.Qt.UserRole))
        node = self.db.get_node(node_id)
        if node is None or node["node_type"] != "connection":
            return
        connection = self.db.get_connection(node_id)
        if connection is None:
            return
        self.host_input.setText(connection.get("host") or "")
        self.port_input.setValue(connection.get("port") or 22)
        self.username_input.setText(connection.get("username") or "")
        self.auth_mode_input.setCurrentText(connection.get("auth_mode") or "password")
        self.remote_dir_input.setText(connection.get("default_remote_dir") or "")
        self.secret_ref_input.setText(connection.get("secret_ref") or "")

    def _save_selected_connection(self) -> None:
        selected_items = self.tree.selectedItems()
        if not selected_items:
            return
        item = selected_items[0]
        node_id = int(item.data(0, QtCore.Qt.UserRole))
        node = self.db.get_node(node_id)
        if node is None or node["node_type"] != "connection":
            return
        self.db.update_connection(
            node_id=node_id,
            host=self.host_input.text(),
            port=self.port_input.value(),
            username=self.username_input.text(),
            auth_mode=self.auth_mode_input.currentText(),
            default_remote_dir=self.remote_dir_input.text(),
            secret_ref=self.secret_ref_input.text(),
        )
        self._append_log(f"Saved connection {node['name']}")

    def _open_connection(self, item: QtWidgets.QTreeWidgetItem, column: int) -> None:
        node_id = int(item.data(0, QtCore.Qt.UserRole))
        node = self.db.get_node(node_id)
        if node is None or node["node_type"] != "connection":
            return
        connection = self.db.get_connection(node_id) or {}
        session = SessionView(
            node["name"],
            connection={"name": node["name"], **connection},
            secret_store=self.secret_store,
        )
        tab_index = self.workspace_tabs.addTab(session, node["name"])
        self.workspace_tabs.setCurrentIndex(tab_index)
        self._append_log(f"Opened connection {node['name']}")

    def _append_log(self, message: str) -> None:
        self.log_view.appendPlainText(message)


def main() -> None:
    if not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY") and os.environ.get("QT_QPA_PLATFORM") is None:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"

    app = QtWidgets.QApplication(sys.argv)
    window = LittyMainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
