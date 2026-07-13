import os
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6 import QtWidgets

from litty.app import LittyMainWindow


class AppTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tempdir, "litty.sqlite")

    def tearDown(self):
        for root, dirs, files in os.walk(self.tempdir, topdown=False):
            for name in files:
                os.remove(os.path.join(root, name))
            for name in dirs:
                os.rmdir(os.path.join(root, name))
        os.rmdir(self.tempdir)

    def test_menu_actions_ignore_checked_flag(self):
        app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        window = LittyMainWindow(db_path=self.db_path)
        with patch("litty.app.QtWidgets.QInputDialog.getText", return_value=("", False)):
            window._add_folder(True)
            window._add_connection(True)
        window.close()
        app.quit()


if __name__ == "__main__":
    unittest.main()
