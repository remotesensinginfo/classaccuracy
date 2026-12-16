# -*- coding: utf-8 -*-
"""
/***************************************************************************
 ClassAccuracyMain
                                 A QGIS plugin
 Manually review the accuracy of a classification
                             -------------------
        begin                : 2015-08-15
        copyright            : (C) 2015 by Pete Bunting
        email                : pfb@aber.ac.uk
        git sha              : $Format:%H$
 ***************************************************************************/

/***************************************************************************
 *                                                                         *
 *   Licensed under the Apache License, Version 2.0 (the "License");       *
 *   you may not use this file except in compliance with the License.      *
 *   You may obtain a copy of the License at                               *
 *                                                                         *
 *       http://www.apache.org/licenses/LICENSE-2.0                        *
 *                                                                         *
 *   Unless required by applicable law or agreed to in writing, software   *
 *   distributed under the License is distributed on an "AS IS" BASIS,     *
 *   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or       *
 *   implied. See the License for the specific language governing          *
 *   permissions and limitations under the License.                        *
 *                                                                         *
 ***************************************************************************/
 This script initializes the plugin, making it known to QGIS.
"""


# noinspection PyPep8Naming
def classFactory(iface):  # pylint: disable=invalid-name
    """Load ClassAccuracyMain class from file ClassAccuracyMain.

    :param iface: A QGIS interface instance.
    :type iface: QgsInterface
    """
    from .rsgisclassacc import ClassAccuracyMain
    return ClassAccuracyMain(iface)
