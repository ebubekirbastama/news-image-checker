"""Offscreen desktop smoke test, executed by CI with Qt installed."""
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@unittest.skipUnless(importlib.util.find_spec("PySide6"), "Qt is not installed in this environment")
class DesktopSmokeTest(unittest.TestCase):
    def test_window_and_results(self):
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QApplication
        from app import APP_NAME, MainWindow
        application = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as directory:
            QSettings.setDefaultFormat(QSettings.Format.IniFormat)
            QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, directory)
            window = MainWindow()
            try:
                self.assertEqual(window.windowTitle(), APP_NAME)
                self.assertEqual(window.sitemap.text(), "")
                self.assertEqual(window.selector.text(), "")
                self.assertFalse(window.csv_button.isEnabled())
                window._total_found(1)
                window._rows_ready([{
                    "Article URL": "https://example.com/story",
                    "Title": "世界のニュース",
                    "Image URL": "",
                    "Status": "Missing image",
                    "Details": "No featured image URL found",
                }])
                self.assertEqual(window.proxy.rowCount(), 1)
                self.assertEqual(window.metrics[0].text(), "1")
                self.assertTrue(window.csv_button.isEnabled())
                window.filter_box.setCurrentText("Valid")
                self.assertEqual(window.proxy.rowCount(), 0)
                self.assertFalse(window.csv_button.isEnabled())
            finally:
                window.close()
                application.processEvents()


if __name__ == "__main__":
    unittest.main()
