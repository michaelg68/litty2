from __future__ import annotations

from PySide6 import QtWidgets

from litty.ssh_client import LittySSHClient


class SessionView(QtWidgets.QWidget):
    def __init__(self, connection_name: str, connection: dict | None = None, secret_store=None, parent: QtWidgets.QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(connection_name)
        self.connection = connection or {}
        self.secret_store = secret_store
        self.client: LittySSHClient | None = None

        layout = QtWidgets.QVBoxLayout(self)
        self.status_label = QtWidgets.QLabel("Disconnected")
        self.status_label.setStyleSheet("color: #666666;")

        self.command_input = QtWidgets.QLineEdit()
        self.command_input.setPlaceholderText("Run a command")
        self.connect_button = QtWidgets.QPushButton("Connect")
        self.run_button = QtWidgets.QPushButton("Run")
        self.connect_button.clicked.connect(self._connect_to_host)
        self.run_button.clicked.connect(self._run_command)
        self.output = QtWidgets.QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setPlainText(f"Session for {connection_name}\n")

        button_row = QtWidgets.QHBoxLayout()
        button_row.addWidget(self.command_input)
        button_row.addWidget(self.connect_button)
        button_row.addWidget(self.run_button)
        layout.addWidget(self.status_label)
        layout.addLayout(button_row)
        layout.addWidget(self.output)

    def _load_secret(self) -> tuple[str | None, str | None, str | None]:
        if not self.secret_store:
            return None, None, None

        secret_ref = self.connection.get("secret_ref")
        if not secret_ref:
            return None, None, None

        secret_value = self.secret_store.load_secret(self.connection.get("name") or self.connection.get("host") or "default", secret_ref)
        if not secret_value:
            return None, None, None

        auth_mode = str(self.connection.get("auth_mode") or "password")
        if auth_mode == "password":
            return secret_value, None, None
        if auth_mode == "private_key":
            return None, secret_value, None
        if auth_mode == "private_key_passphrase":
            return None, secret_value, secret_value
        return secret_value, None, None

    def _connect_to_host(self) -> None:
        if self.client is not None:
            self._append_output("Already connected")
            return

        host = self.connection.get("host") or ""
        port = int(self.connection.get("port") or 22)
        username = self.connection.get("username") or ""
        password, private_key, passphrase = self._load_secret()

        if not host or not username:
            self._append_output("Connection details are incomplete")
            self.status_label.setText("Incomplete")
            return

        self.client = LittySSHClient(host=host, port=port, username=username, password=password, private_key=private_key, passphrase=passphrase)
        try:
            self.client.connect()
            self.status_label.setText("Connected")
            self._append_output(f"Connected to {host}:{port}")
        except Exception as exc:  # pragma: no cover - exercised through runtime integration
            self.client = None
            self.status_label.setText("Connection failed")
            self._append_output(f"Connection failed: {exc}")

    def _run_command(self) -> None:
        command = self.command_input.text().strip()
        if not command:
            return
        if self.client is None:
            self._connect_to_host()
        if self.client is None:
            return

        try:
            stdout, stderr = self.client.exec_command(command)
            self._append_output(f"$ {command}")
            if stdout:
                self._append_output(stdout)
            if stderr:
                self._append_output(stderr)
        except Exception as exc:  # pragma: no cover - exercised through runtime integration
            self._append_output(f"Command failed: {exc}")

    def _append_output(self, message: str) -> None:
        self.output.appendPlainText(message.strip())

    def closeEvent(self, event) -> None:
        if self.client is not None:
            self.client.close()
        super().closeEvent(event)
