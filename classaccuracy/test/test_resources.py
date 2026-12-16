# coding=utf-8
"""Resources test.

.. note:: Licensed under the Apache License, Version 2.0 (the "License");
     you may not use this file except in compliance with the License.
     You may obtain a copy of the License at

         http://www.apache.org/licenses/LICENSE-2.0

     Unless required by applicable law or agreed to in writing, software
     distributed under the License is distributed on an "AS IS" BASIS,
     WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or
     implied. See the License for the specific language governing
     permissions and limitations under the License.

"""

__author__ = 'pfb@aber.ac.uk'
__date__ = '2015-08-15'
__copyright__ = 'Copyright 2015, Pete Bunting'

import os
import unittest

try:
    from qgis.PyQt.QtGui import QIcon
    from .utilities import get_qgis_app
    HAS_QGIS = get_qgis_app()[0] is not None
except ImportError:
    HAS_QGIS = False

ICON_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'icon.png')


@unittest.skipUnless(HAS_QGIS, "QGIS environment is not available")
class ClassAccuracyMainResourcesTest(unittest.TestCase):
    """Test resources work."""

    def test_icon_png(self):
        """Test we can load the plugin icon from the plugin directory."""
        self.assertTrue(os.path.isfile(ICON_PATH))
        icon = QIcon(ICON_PATH)
        self.assertFalse(icon.isNull())


if __name__ == "__main__":
    unittest.main()



