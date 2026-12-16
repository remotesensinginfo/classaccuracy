# coding=utf-8
"""Safe Translations Test.

.. note:: This program is free software; you can redistribute it and/or modify
     it under the terms of the GNU General Public License as published by
     the Free Software Foundation; either version 2 of the License, or
     (at your option) any later version.

"""
import os
import unittest

try:
    from qgis.PyQt.QtCore import QCoreApplication, QTranslator
    from .utilities import get_qgis_app
    HAS_QGIS = get_qgis_app()[0] is not None
except ImportError:
    HAS_QGIS = False


@unittest.skipUnless(HAS_QGIS, "QGIS environment is not available")
class SafeTranslationsTest(unittest.TestCase):
    """Test translations work."""

    def setUp(self):
        """Runs before each test."""
        os.environ.pop('LANG', None)

    def tearDown(self):
        """Runs after each test."""
        os.environ.pop('LANG', None)

    def test_qgis_translations(self):
        """Test that translations work."""
        dir_path = os.path.abspath(os.path.join(__file__, os.pardir, os.pardir))
        file_path = os.path.join(dir_path, 'i18n', 'af.qm')
        if not os.path.exists(file_path):
            self.skipTest("Compiled translation file af.qm is not present")
        translator = QTranslator()
        translator.load(file_path)
        QCoreApplication.installTranslator(translator)

        expected_message = 'Goeie more'
        real_message = QCoreApplication.translate("@default", 'Good morning')
        self.assertEqual(real_message, expected_message)


if __name__ == "__main__":
    unittest.main()
