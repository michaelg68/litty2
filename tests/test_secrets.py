import os
import tempfile
import unittest

from litty import secrets


class SecretStoreTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.mkdtemp()
        self.store = secrets.SecretStore(os.path.join(self.tempdir, "secrets.json"))

    def tearDown(self):
        for root, dirs, files in os.walk(self.tempdir, topdown=False):
            for name in files:
                os.remove(os.path.join(root, name))
            for name in dirs:
                os.rmdir(os.path.join(root, name))
        os.rmdir(self.tempdir)

    def test_round_trip_secret(self):
        self.store.save_secret("app01", "password", "s3cr3t")
        self.assertEqual(self.store.load_secret("app01", "password"), "s3cr3t")


if __name__ == "__main__":
    unittest.main()
