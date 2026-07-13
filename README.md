# Litty

Litty is a desktop SSH/SFTP connection manager for Windows environments with an offline-first design.

## Structure

- `litty/app.py`: PySide6 main window and connection tree UI.
- `litty/storage.py`: SQLite-backed tree and connection metadata persistence.
- `litty/ssh_client.py`: Paramiko-based SSH/SFTP client wrapper.
- `tests/`: regression tests for the storage layer.

## Run locally

```bash
python3 -m pytest -q
python3 -m litty.app
```

## Packaging

PyInstaller can be used later for Windows distribution.
