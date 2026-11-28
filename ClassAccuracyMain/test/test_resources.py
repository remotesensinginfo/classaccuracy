# coding=utf-8
"""Resources test.

.. note:: This program is free software; you can redistribute it and/or modify
     it under the terms of the GNU General Public License as published by
     the Free Software Foundation; either version 2 of the License, or
     (at your option) any later version.

"""

__author__ = 'pfb@aber.ac.uk'
__date__ = '2015-08-15'
__copyright__ = 'Copyright 2015, Pete Bunting'

import unittest

try:
    from qgis.PyQt.QtGui import QIcon
    from .utilities import get_qgis_app
    import resources_rc  # pylint: disable=unused-import
    HAS_QGIS = get_qgis_app()[0] is not None
except ImportError:
    HAS_QGIS = False


@unittest.skipUnless(HAS_QGIS, "QGIS environment is not available")
class ClassAccuracyMainResourcesTest(unittest.TestCase):
    """Test resources work."""

    def test_icon_png(self):
        """Test we can load the plugin icon resource."""
        path = ':/plugins/ClassAccuracyMain/icon.png'
        icon = QIcon(path)
        self.assertFalse(icon.isNull())


if __name__ == "__main__":
    unittest.main()



