import os
import sqlite3
import tempfile
import unittest

from litty import storage


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tempdir, "litty.sqlite")
        self.db = storage.LittyDB(self.db_path)

    def tearDown(self):
        self.db.close()
        for root, dirs, files in os.walk(self.tempdir, topdown=False):
            for name in files:
                os.remove(os.path.join(root, name))
            for name in dirs:
                os.rmdir(os.path.join(root, name))
        os.rmdir(self.tempdir)

    def test_create_and_read_tree_nodes(self):
        node_id = self.db.add_node(name="Siebel", node_type="folder")
        child_id = self.db.add_node(name="DEV", node_type="folder", parent_id=node_id)
        connection_id = self.db.add_node(name="app01", node_type="connection", parent_id=child_id)

        nodes = self.db.list_nodes()
        self.assertEqual(len(nodes), 3)
        self.assertEqual(nodes[0]["name"], "Siebel")
        self.assertEqual(nodes[1]["name"], "DEV")
        self.assertEqual(nodes[2]["name"], "app01")

        connection = self.db.get_node(connection_id)
        self.assertEqual(connection["name"], "app01")
        self.assertEqual(connection["node_type"], "connection")

    def test_update_and_delete_node(self):
        node_id = self.db.add_node(name="CTM", node_type="folder")
        self.db.update_node(node_id, name="CTM-Prod")
        self.db.delete_node(node_id)
        self.assertIsNone(self.db.get_node(node_id))

    def test_update_connection_details(self):
        node_id = self.db.add_node(name="app01", node_type="connection")
        self.db.add_connection(node_id=node_id, host="old-host", username="root")
        self.db.update_connection(
            node_id=node_id,
            host="new-host",
            port=2222,
            username="deploy",
            auth_mode="private_key",
            default_remote_dir="/srv/app",
            secret_ref="secret-id",
        )

        connection = self.db.get_connection(node_id)
        self.assertEqual(connection["host"], "new-host")
        self.assertEqual(connection["port"], 2222)
        self.assertEqual(connection["username"], "deploy")
        self.assertEqual(connection["auth_mode"], "private_key")
        self.assertEqual(connection["default_remote_dir"], "/srv/app")
        self.assertEqual(connection["secret_ref"], "secret-id")

    def test_remember_and_read_host_key(self):
        self.db.remember_host_key("example.com", "SHA256:abc123")
        self.assertEqual(self.db.get_host_key("example.com"), "SHA256:abc123")

    def test_initialize_database_with_missing_parent_directory(self):
        nested_path = os.path.join(self.tempdir, "nested", "state", "litty.sqlite")
        db = storage.LittyDB(nested_path)
        self.assertTrue(os.path.exists(nested_path))
        db.close()


if __name__ == "__main__":
    unittest.main()
