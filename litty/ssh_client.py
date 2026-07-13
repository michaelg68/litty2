from __future__ import annotations

import os
import socket
import threading
from typing import Optional

import paramiko


class LittySSHClient:
    def __init__(self, host: str, port: int, username: str, password: Optional[str] = None, private_key: Optional[str] = None, passphrase: Optional[str] = None):
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.private_key = private_key
        self.passphrase = passphrase
        self.client = paramiko.SSHClient()
        self.client.set_missing_host_key_policy(paramiko.WarningPolicy())

    def connect(self) -> None:
        if self.private_key:
            key = paramiko.RSAKey.from_private_key_file(self.private_key, password=self.passphrase)
            self.client.connect(hostname=self.host, port=self.port, username=self.username, pkey=key, look_for_keys=False)
        else:
            self.client.connect(hostname=self.host, port=self.port, username=self.username, password=self.password, look_for_keys=False)

    def exec_command(self, command: str):
        stdin, stdout, stderr = self.client.exec_command(command)
        return stdout.read().decode(), stderr.read().decode()

    def open_sftp(self):
        return self.client.open_sftp()

    def close(self) -> None:
        self.client.close()
