import json
import os
from typing import Optional


class SecretStore:
    def __init__(self, path: str):
        self.path = path
        self._ensure_parent_dir()
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as handle:
                self._data = json.load(handle)
        else:
            self._data = {}

    def _ensure_parent_dir(self) -> None:
        parent = os.path.dirname(self.path)
        if parent:
            os.makedirs(parent, exist_ok=True)

    def save_secret(self, key: str, secret_name: str, value: str) -> None:
        bucket = self._data.setdefault(key, {})
        bucket[secret_name] = value
        self._persist()

    def load_secret(self, key: str, secret_name: str) -> Optional[str]:
        return self._data.get(key, {}).get(secret_name)

    def _persist(self) -> None:
        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump(self._data, handle, indent=2)
