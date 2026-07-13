import os
import sqlite3
from typing import Optional


class LittyDB:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._connect()
        self._initialize_schema()

    def _connect(self) -> None:
        parent_dir = os.path.dirname(self.db_path)
        if parent_dir:
            os.makedirs(parent_dir, exist_ok=True)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")

    def _initialize_schema(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS tree_nodes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                parent_id INTEGER,
                name TEXT NOT NULL,
                node_type TEXT NOT NULL,
                sort_order INTEGER DEFAULT 0,
                metadata TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(parent_id) REFERENCES tree_nodes(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS connections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                node_id INTEGER NOT NULL UNIQUE,
                host TEXT,
                port INTEGER DEFAULT 22,
                username TEXT,
                auth_mode TEXT DEFAULT 'password',
                default_remote_dir TEXT,
                secret_ref TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(node_id) REFERENCES tree_nodes(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS known_hosts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                host TEXT NOT NULL,
                fingerprint TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def add_node(self, name: str, node_type: str, parent_id: Optional[int] = None, metadata: Optional[str] = None) -> int:
        cursor = self.conn.execute(
            "INSERT INTO tree_nodes (parent_id, name, node_type, metadata) VALUES (?, ?, ?, ?)",
            (parent_id, name, node_type, metadata),
        )
        self.conn.commit()
        return int(cursor.lastrowid)

    def list_nodes(self):
        return [dict(row) for row in self.conn.execute(
            "SELECT id, parent_id, name, node_type, sort_order, metadata FROM tree_nodes ORDER BY COALESCE(parent_id, -1), sort_order, name"
        )]

    def get_node(self, node_id: int):
        row = self.conn.execute(
            "SELECT id, parent_id, name, node_type, sort_order, metadata FROM tree_nodes WHERE id = ?",
            (node_id,),
        ).fetchone()
        return dict(row) if row else None

    def update_node(self, node_id: int, name: Optional[str] = None, metadata: Optional[str] = None) -> None:
        if name is not None:
            self.conn.execute("UPDATE tree_nodes SET name = ? WHERE id = ?", (name, node_id))
        if metadata is not None:
            self.conn.execute("UPDATE tree_nodes SET metadata = ? WHERE id = ?", (metadata, node_id))
        self.conn.commit()

    def delete_node(self, node_id: int) -> None:
        self.conn.execute("DELETE FROM tree_nodes WHERE id = ?", (node_id,))
        self.conn.commit()

    def add_connection(self, node_id: int, host: str, username: str, auth_mode: str = "password", port: int = 22, default_remote_dir: Optional[str] = None, secret_ref: Optional[str] = None) -> int:
        cursor = self.conn.execute(
            "INSERT INTO connections (node_id, host, port, username, auth_mode, default_remote_dir, secret_ref) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (node_id, host, port, username, auth_mode, default_remote_dir, secret_ref),
        )
        self.conn.commit()
        return int(cursor.lastrowid)

    def update_connection(self, node_id: int, host: Optional[str] = None, port: Optional[int] = None, username: Optional[str] = None, auth_mode: Optional[str] = None, default_remote_dir: Optional[str] = None, secret_ref: Optional[str] = None) -> None:
        updates = []
        values = []
        if host is not None:
            updates.append("host = ?")
            values.append(host)
        if port is not None:
            updates.append("port = ?")
            values.append(port)
        if username is not None:
            updates.append("username = ?")
            values.append(username)
        if auth_mode is not None:
            updates.append("auth_mode = ?")
            values.append(auth_mode)
        if default_remote_dir is not None:
            updates.append("default_remote_dir = ?")
            values.append(default_remote_dir)
        if secret_ref is not None:
            updates.append("secret_ref = ?")
            values.append(secret_ref)
        if not updates:
            return
        values.append(node_id)
        self.conn.execute(f"UPDATE connections SET {', '.join(updates)} WHERE node_id = ?", values)
        self.conn.commit()

    def get_connection(self, node_id: int):
        row = self.conn.execute(
            "SELECT * FROM connections WHERE node_id = ?",
            (node_id,),
        ).fetchone()
        return dict(row) if row else None

    def remember_host_key(self, host: str, fingerprint: str) -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO known_hosts (host, fingerprint) VALUES (?, ?)",
            (host, fingerprint),
        )
        self.conn.commit()

    def get_host_key(self, host: str):
        row = self.conn.execute(
            "SELECT fingerprint FROM known_hosts WHERE host = ?",
            (host,),
        ).fetchone()
        return row[0] if row else None
