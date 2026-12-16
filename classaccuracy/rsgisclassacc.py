# -*- coding: utf-8 -*-
"""
/***************************************************************************
 ClassAccuracyMain
                                 A QGIS plugin
 Manually review the accuracy of a classification
                              -------------------
        begin                : 2015-08-15
        git sha              : $Format:%H$
        copyright            : (C) 2015 by Pete Bunting
        email                : pfb@aber.ac.uk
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
"""

import os.path
from qgis.PyQt.QtCore import QSettings, QTranslator, QCoreApplication
from qgis.PyQt.QtGui import QIcon

try:
    # Qt6 (QGIS 4) location; QGIS >= 3.34 also provides it here
    from qgis.PyQt.QtGui import QAction
except ImportError:
    # Qt5 location for older QGIS 3 releases
    from qgis.PyQt.QtWidgets import QAction

# Import the code for the dialog
from .rsgisclassacc_dialog import ClassAccuracyMainDialog


class ClassAccuracyMain:
    """QGIS Plugin Implementation."""

    def __init__(self, iface):
        """Constructor.

        :param iface: An interface instance that will be passed to this class
            which provides the hook by which you can manipulate the QGIS
            application at run time.
        :type iface: QgsInterface
        """
        # Save reference to the QGIS interface
        self.iface = iface
        # initialize plugin directory
        self.plugin_dir = os.path.dirname(__file__)
        # initialize locale
        self.translator = None
        locale_val = QSettings().value('locale/userLocale', 'en')
        locale = str(locale_val)[:2] if locale_val else 'en'
        locale_path = os.path.join(
            self.plugin_dir,
            'i18n',
            'ClassAccuracyMain_{}.qm'.format(locale))

        if os.path.exists(locale_path):
            translator = QTranslator()
            if translator.load(locale_path):
                self.translator = translator
                QCoreApplication.installTranslator(self.translator)

        # Create the dialog (after translation) and keep reference
        parent_win = self.iface.mainWindow() if self.iface is not None else None
        self.dlg = ClassAccuracyMainDialog(parent=parent_win, iface=self.iface)

        # Declare instance attributes
        self.actions = []
        self.menu = self.tr('&ClassAccuracy')
        # Setup toolbar - if needed.
        self.toolbar = self.iface.addToolBar('ClassAccuracyMain')
        if self.toolbar is not None:
            self.toolbar.setObjectName('ClassAccuracyMain')

    # noinspection PyMethodMayBeStatic
    def tr(self, message):
        """Get the translation for a string using Qt translation API.

        :param message: String for translation.
        :type message: str

        :returns: Translated version of message.
        :rtype: str
        """
        return QCoreApplication.translate('ClassAccuracyMain', message)

    def add_action(
        self,
        icon_path,
        text,
        callback,
        enabled_flag=True,
        add_to_menu=True,
        add_to_toolbar=True,
        status_tip=None,
        whats_this=None,
        parent=None):
        """Add a toolbar icon to the toolbar.

        :param icon_path: Path to the icon for this action.
        :type icon_path: str
        :param text: Text that should be shown in menu items for this action.
        :type text: str
        :param callback: Function to be called when the action is triggered.
        :type callback: function
        :param enabled_flag: A flag indicating if the action should be enabled by default.
        :type enabled_flag: bool
        :param add_to_menu: Flag indicating whether the action should also be added to the menu.
        :type add_to_menu: bool
        :param add_to_toolbar: Flag indicating whether the action should also be added to the toolbar.
        :type add_to_toolbar: bool
        :param status_tip: Optional text to show in a popup when mouse pointer hovers over the action.
        :type status_tip: str
        :param parent: Parent widget for the new action.
        :type parent: QWidget
        :param whats_this: Optional text to show in the status bar when the mouse pointer hovers over the action.

        :returns: The action that was created.
        :rtype: QAction
        """
        icon = QIcon(icon_path)
        action = QAction(icon, text, parent)
        action.triggered.connect(callback)
        action.setEnabled(enabled_flag)

        if status_tip is not None:
            action.setStatusTip(status_tip)

        if whats_this is not None:
            action.setWhatsThis(whats_this)

        if add_to_toolbar and self.toolbar is not None:
            self.toolbar.addAction(action)

        if add_to_menu:
            self.iface.addPluginToMenu(
                self.menu,
                action)

        self.actions.append(action)

        return action

    def initGui(self):
        """Create the menu entries and toolbar icons inside the QGIS GUI."""
        icon_path = os.path.join(self.plugin_dir, 'icon.png')
        self.add_action(
            icon_path,
            text=self.tr('Class Accuracy'),
            callback=self.run,
            parent=self.iface.mainWindow())

    def unload(self):
        """Removes the plugin menu item and icon from QGIS GUI."""
        if self.dlg is not None:
            self.dlg.finishProcessing()
            self.dlg.close()

        for action in self.actions:
            self.iface.removePluginMenu(
                self.menu,
                action)
            self.iface.removeToolBarIcon(action)
        self.actions.clear()

        if self.translator is not None:
            QCoreApplication.removeTranslator(self.translator)
            self.translator = None

        # remove the toolbar
        if self.toolbar is not None:
            main_win = self.iface.mainWindow() if self.iface is not None else None
            if main_win is not None and hasattr(main_win, 'removeToolBar'):
                main_win.removeToolBar(self.toolbar)
            self.toolbar.deleteLater()
            self.toolbar = None

    def run(self):
        """Run method that performs all the real work"""
        if not self.dlg.started:
            self.dlg.populateLayers()
        self.dlg.show()
        self.dlg.raise_()
        self.dlg.activateWindow()


