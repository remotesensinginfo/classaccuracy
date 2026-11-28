# coding=utf-8
"""QGIS plugin implementation.

.. note:: This program is free software; you can redistribute it and/or modify
     it under the terms of the GNU General Public License as published by
     the Free Software Foundation; either version 2 of the License, or
     (at your option) any later version.

.. note:: This source code was copied from the 'postgis viewer' application
     with original authors:
     Copyright (c) 2010 by Ivan Mincik, ivan.mincik@gista.sk
     Copyright (c) 2011 German Carrillo, geotux_tuxman@linuxmail.org
     Copyright (c) 2014 Tim Sutton, tim@linfiniti.com

"""

__author__ = 'tim@linfiniti.com'
__revision__ = '$Format:%H$'
__date__ = '10/01/2011'
__copyright__ = (
    'Copyright (c) 2010 by Ivan Mincik, ivan.mincik@gista.sk and '
    'Copyright (c) 2011 German Carrillo, geotux_tuxman@linuxmail.org'
    'Copyright (c) 2014 Tim Sutton, tim@linfiniti.com'
)

import logging
from qgis.PyQt.QtCore import QObject, pyqtSlot, pyqtSignal
from qgis.core import QgsMapLayer, QgsProject
LOGGER = logging.getLogger('QGIS')


# noinspection PyMethodMayBeStatic,PyPep8Naming
class QgisInterface(QObject):
    """Class to expose QGIS objects and functions to plugins.

    This class is here for enabling us to run unit tests only,
    so most methods are simply stubs.
    """
    currentLayerChanged = pyqtSignal(QgsMapLayer)

    def __init__(self, canvas):
        """Constructor.

        :param canvas: Map canvas instance.
        """
        super().__init__()
        self.canvas = canvas
        LOGGER.debug('Initialising canvas...')
        QgsProject.instance().layersAdded.connect(self.addLayers)
        QgsProject.instance().layerWasAdded.connect(self.addLayer)
        QgsProject.instance().removeAll.connect(self.removeAllLayers)

        self.destCrs = None

    @pyqtSlot(list)
    def addLayers(self, layers):
        """Handle layers being added to the project so they show up in canvas."""
        current_layers = list(self.canvas.layers())
        final_layers = current_layers + list(layers)
        self.canvas.setLayers(final_layers)

    @pyqtSlot('QgsMapLayer*')
    def addLayer(self, layer):
        """Handle a layer being added to the project."""
        pass

    @pyqtSlot()
    def removeAllLayers(self):
        """Remove layers from the canvas before they get deleted."""
        self.canvas.setLayers([])

    def newProject(self):
        """Create new project."""
        QgsProject.instance().removeAllMapLayers()

    # ---------------- API Mock for QgsInterface follows -------------------

    def zoomFull(self):
        """Zoom to the map full extent."""
        pass

    def zoomToPrevious(self):
        """Zoom to previous view extent."""
        pass

    def zoomToNext(self):
        """Zoom to next view extent."""
        pass

    def zoomToActiveLayer(self):
        """Zoom to extent of active layer."""
        pass

    def addVectorLayer(self, path, base_name, provider_key):
        """Add a vector layer."""
        pass

    def addRasterLayer(self, path, base_name):
        """Add a raster layer."""
        pass

    def activeLayer(self):
        """Get pointer to the active layer."""
        layers = QgsProject.instance().mapLayers()
        for item in layers:
            return layers[item]
        return None

    def addToolBarIcon(self, action):
        """Add an icon to the plugins toolbar."""
        pass

    def removeToolBarIcon(self, action):
        """Remove an action (icon) from the plugin toolbar."""
        pass

    def addToolBar(self, name):
        """Add toolbar with specified name."""
        pass

    def mapCanvas(self):
        """Return a pointer to the map canvas."""
        return self.canvas

    def mainWindow(self):
        """Return a pointer to the main window."""
        pass

    def addDockWidget(self, area, dock_widget):
        """Add a dock widget to the main window."""
        pass

    def legendInterface(self):
        """Get the legend."""
        return self.canvas
