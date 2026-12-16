# coding=utf-8
"""Dialog test.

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
from __future__ import absolute_import

__author__ = 'pfb@aber.ac.uk'
__date__ = '2015-08-15'
__copyright__ = 'Copyright 2015, Pete Bunting'

import csv
import os
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

try:
    from qgis.PyQt import QtCore, QtGui, QtWidgets
    from qgis.core import QgsApplication  # noqa: F401
    from .utilities import get_qgis_app

    get_qgis_app()
    USING_REAL_QGIS = True
except ImportError:
    USING_REAL_QGIS = False
    from PyQt6 import QtCore, QtGui, QtWidgets

    if 'qgis' not in sys.modules:
        qgis_mod = types.ModuleType('qgis')
        pyqt_mod = types.ModuleType('qgis.PyQt')
        pyqt_mod.QtCore = QtCore
        pyqt_mod.QtGui = QtGui
        pyqt_mod.QtWidgets = QtWidgets

        utils_mod = types.ModuleType('qgis.utils')
        utils_mod.iface = None

        core_mod = types.ModuleType('qgis.core')
        core_mod.NULL = object()

        class _FakeRect:
            def __init__(self, xmin=0.0, ymin=0.0, xmax=1.0, ymax=1.0, is_null=False):
                self._xmin = xmin
                self._ymin = ymin
                self._xmax = xmax
                self._ymax = ymax
                self._is_null = is_null

            def isNull(self):
                return self._is_null

            def width(self):
                return self._xmax - self._xmin

            def height(self):
                return self._ymax - self._ymin

            def center(self):
                return ((self._xmin + self._xmax) / 2.0, (self._ymin + self._ymax) / 2.0)

            def buffered(self, buf):
                return _FakeRect(
                    self._xmin - buf,
                    self._ymin - buf,
                    self._xmax + buf,
                    self._ymax + buf,
                    is_null=self._is_null,
                )

        class _FakeCrs:
            def __init__(self, authid='EPSG:4326', valid=True):
                self._authid = authid
                self._valid = valid

            def isValid(self):
                return self._valid

            def __eq__(self, other):
                return isinstance(other, _FakeCrs) and self._authid == other._authid

        class _FakeCoordinateTransform:
            def __init__(self, src, dst, project):
                self.src = src
                self.dst = dst

            def transformBoundingBox(self, rect):
                return rect

        class _FakeFeatureRequest:
            class Flag:
                NoGeometry = 1

            def setFlags(self, _flags):
                return self

            def setSubsetOfAttributes(self, _attrs):
                return self

        class _FakeField:
            def __init__(self, name):
                self._name = name

            def name(self):
                return self._name

        class _FakeFields:
            def __init__(self, names):
                self._names = list(names)

            def size(self):
                return len(self._names)

            def field(self, idx):
                return _FakeField(self._names[idx])

            def indexFromName(self, name):
                try:
                    return self._names.index(name)
                except ValueError:
                    return -1

        class _FakeFeature:
            def __init__(self, fid, attrs, field_names):
                self._fid = fid
                self._attrs = dict(attrs)
                self._field_names = field_names

            def id(self):
                return self._fid

            def isValid(self):
                return True

            def __getitem__(self, key):
                if isinstance(key, int):
                    key = self._field_names[key]
                return self._attrs.get(key)

        class _FakeVectorLayer:
            def __init__(self, name, field_names, rows, layer_id=None, crs='EPSG:4326'):
                self._name = name
                self._id = layer_id or f"id_{name}"
                self._field_names = list(field_names)
                self._rows = {fid: dict(attrs) for fid, attrs in rows}
                self._order = [fid for fid, _ in rows]
                self._selected = []
                self._editable = False
                self._crs = _FakeCrs(crs)
                self.commit_count = 0

            def name(self):
                return self._name

            def id(self):
                return self._id

            def fields(self):
                return _FakeFields(self._field_names)

            def featureCount(self):
                return len(self._order)

            def getFeatures(self, _req=None):
                return [_FakeFeature(fid, self._rows[fid], self._field_names) for fid in self._order]

            def getFeature(self, fid):
                return _FakeFeature(fid, self._rows[fid], self._field_names)

            def selectByIds(self, ids):
                self._selected = list(ids)

            def selectedFeatureCount(self):
                return len(self._selected)

            def selectedFeatures(self):
                return [self.getFeature(fid) for fid in self._selected]

            def boundingBoxOfSelected(self):
                if not self._selected:
                    return _FakeRect(is_null=True)
                return _FakeRect(0.0, 0.0, 0.0, 0.0, is_null=False)

            def crs(self):
                return self._crs

            def isEditable(self):
                return self._editable

            def startEditing(self):
                self._editable = True
                return True

            def commitChanges(self):
                self._editable = False
                self.commit_count += 1
                return True

            def commitErrors(self):
                return []

            def changeAttributeValue(self, fid, field_idx, value):
                field_name = self._field_names[field_idx]
                self._rows[fid][field_name] = value

        class _FakeRasterLayer:
            def __init__(self, name, layer_id=None):
                self._name = name
                self._id = layer_id or f"raster_{name}"

            def name(self):
                return self._name

            def id(self):
                return self._id

        class _FakeProject:
            _instance = None

            def __init__(self):
                self._layers = {}

            @classmethod
            def instance(cls):
                if cls._instance is None:
                    cls._instance = cls()
                return cls._instance

            def mapLayers(self):
                return dict(self._layers)

            def addMapLayer(self, layer):
                self._layers[layer.id()] = layer

            def removeAllMapLayers(self):
                self._layers.clear()

        class _FakeVectorLayerUtils:
            @staticmethod
            def getValues(layer, field_name):
                idx = layer.fields().indexFromName(field_name)
                if idx < 0:
                    return [], False
                vals = [feat[field_name] for feat in layer.getFeatures()]
                return vals, True

        core_mod.QgsCoordinateTransform = _FakeCoordinateTransform
        core_mod.QgsFeatureRequest = _FakeFeatureRequest
        core_mod.QgsProject = _FakeProject
        core_mod.QgsVectorLayer = _FakeVectorLayer
        core_mod.QgsVectorLayerUtils = _FakeVectorLayerUtils
        core_mod._FakeRasterLayer = _FakeRasterLayer

        qgis_mod.PyQt = pyqt_mod
        qgis_mod.utils = utils_mod
        qgis_mod.core = core_mod

        sys.modules['qgis'] = qgis_mod
        sys.modules['qgis.PyQt'] = pyqt_mod
        sys.modules['qgis.PyQt.QtCore'] = QtCore
        sys.modules['qgis.PyQt.QtGui'] = QtGui
        sys.modules['qgis.PyQt.QtWidgets'] = QtWidgets
        sys.modules['qgis.utils'] = utils_mod
        sys.modules['qgis.core'] = core_mod

    APP = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

from qgis.core import NULL, QgsProject, QgsVectorLayer
from classaccuracy.rsgisclassacc import ClassAccuracyMain
from classaccuracy.rsgisclassacc_dialog import (
    ClassAccuracyMainDialog,
    ClassNamesQComboBox,
    compute_error_matrix,
    format_scale,
    is_feature_processed,
    normalize_class_value,
    parse_scale_text,
)


class _StubMapSettings:
    def __init__(self, crs):
        self._crs = crs

    def destinationCrs(self):
        return self._crs


class _StubMapCanvas:
    def __init__(self, layer_crs):
        self._layers = []
        self.extent = None
        self.center = None
        self.map_scale = 10000.0
        self.refresh_count = 0
        self.selection_color = None
        self._crs = layer_crs

    def setLayers(self, layers):
        self._layers = list(layers)

    def layers(self):
        return list(self._layers)

    def setSelectionColor(self, color):
        self.selection_color = color

    def mapSettings(self):
        return _StubMapSettings(self._crs)

    def setExtent(self, box):
        self.extent = box

    def setCenter(self, center):
        self.center = center

    def zoomScale(self, scale):
        self.map_scale = scale

    def scale(self):
        return self.map_scale

    def refresh(self):
        self.refresh_count += 1


class _StubIface:
    def __init__(self, canvas):
        self._canvas = canvas
        self._toolbar = QtWidgets.QToolBar()
        self.added_menu_actions = []
        self.removed_menu_actions = []

    def mapCanvas(self):
        return self._canvas

    def mainWindow(self):
        return None

    def addToolBar(self, _name):
        return self._toolbar

    def addPluginToMenu(self, menu, action):
        self.added_menu_actions.append((menu, action))

    def removePluginMenu(self, menu, action):
        self.removed_menu_actions.append((menu, action))

    def removeToolBarIcon(self, _action):
        pass


class HelperFunctionsTest(unittest.TestCase):
    """Tests for normalization, processed flag checks, and error matrix math."""

    def test_normalize_class_value(self):
        self.assertIsNone(normalize_class_value(None))
        self.assertIsNone(normalize_class_value(NULL))
        self.assertIsNone(normalize_class_value(""))
        self.assertIsNone(normalize_class_value("   "))
        self.assertIsNone(normalize_class_value("NULL"))
        self.assertEqual(normalize_class_value(1), "1")
        self.assertEqual(normalize_class_value(" Forest "), "Forest")

    def test_is_feature_processed(self):
        self.assertFalse(is_feature_processed(None))
        self.assertFalse(is_feature_processed(NULL))
        self.assertFalse(is_feature_processed(0))
        self.assertFalse(is_feature_processed("0"))
        self.assertFalse(is_feature_processed(""))
        self.assertTrue(is_feature_processed(1))
        self.assertTrue(is_feature_processed("1"))
        self.assertTrue(is_feature_processed(True))

    def test_compute_error_matrix_standard(self):
        img = ["Forest", "Forest", "Water", "Urban"]
        grd = ["Forest", "Water", "Water", "Urban"]
        stats = compute_error_matrix(img, grd, ["Forest", "Water", "Urban"])

        self.assertEqual(stats['total'], 4)
        self.assertEqual(stats['skipped_count'], 0)
        self.assertEqual(stats['overall_corr_count'], 3)
        self.assertAlmostEqual(stats['overall_acc'], 75.0)
        self.assertEqual(stats['err_matrix'].tolist(), [
            [1, 1, 0],
            [0, 1, 0],
            [0, 0, 1],
        ])
        self.assertAlmostEqual(stats['user_acc'][0], 50.0)
        self.assertAlmostEqual(stats['producer_acc'][1], 50.0)
        self.assertGreater(stats['kappa'], 0.0)

    def test_compute_error_matrix_skips_null_and_handles_single_class_kappa(self):
        img = [1, 1, 1]
        grd = [1, None, "1"]
        stats = compute_error_matrix(img, grd, [1])

        self.assertEqual(stats['total'], 2)
        self.assertEqual(stats['skipped_count'], 1)
        self.assertAlmostEqual(stats['overall_acc'], 100.0)
        self.assertEqual(stats['kappa'], 0.0)


class ClassAccuracyDialogTest(unittest.TestCase):
    """Tests for ClassNamesQComboBox, ClassAccuracyMainDialog, and ClassAccuracyMain."""

    def setUp(self):
        QgsProject.instance().removeAllMapLayers()
        if USING_REAL_QGIS:
            self.layer = QgsVectorLayer(
                "Point?crs=EPSG:4326&field=classified:string&field=truth:string&field=processed:integer",
                "sample_points",
                "memory",
            )
            from qgis.core import QgsFeature, QgsGeometry, QgsPointXY, QgsRasterLayer

            feats = []
            for idx, (cls, tr, proc) in enumerate([
                ("Forest", "", 0),
                ("Water", "Water", 1),
                ("Urban", "", 0),
            ]):
                f = QgsFeature(self.layer.fields())
                f.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(float(idx), float(idx))))
                f.setAttributes([cls, tr, proc])
                feats.append(f)
            self.layer.dataProvider().addFeatures(feats)
            self.raster_layer = QgsRasterLayer(
                os.path.join(os.path.dirname(__file__), "tenbytenraster.asc"),
                "test_raster",
            )
        else:
            from qgis.core import _FakeRasterLayer

            self.layer = QgsVectorLayer(
                "sample_points",
                ["classified", "truth", "processed"],
                [
                    (10, {"classified": "Forest", "truth": None, "processed": 0}),
                    (20, {"classified": "Water", "truth": "Water", "processed": 1}),
                    (30, {"classified": "Urban", "truth": "", "processed": 0}),
                ],
            )
            self.raster_layer = _FakeRasterLayer("test_raster")

        QgsProject.instance().addMapLayer(self.raster_layer)
        QgsProject.instance().addMapLayer(self.layer)

        self.canvas = _StubMapCanvas(self.layer.crs())
        self.canvas.setLayers([self.raster_layer, self.layer])
        self.iface = _StubIface(self.canvas)
        self.dialog = ClassAccuracyMainDialog(None, iface=self.iface)
        self.dialog.populateLayers()

    def tearDown(self):
        self.dialog.finishProcessing()
        self.dialog.close()
        QgsProject.instance().removeAllMapLayers()

    def test_populate_layers_filters_out_raster(self):
        self.assertEqual(self.dialog.availLayersCombo.count(), 1)
        self.assertEqual(self.dialog.availLayersCombo.itemText(0), "sample_points")
        self.assertEqual(self.dialog.classNameCombo.count(), 3)

    def test_combo_keyboard_shortcuts(self):
        combo = ClassNamesQComboBox()
        combo.addItems(["Forest", "Water", "Urban"])
        received = []
        combo.nextFeatSignal.connect(lambda: received.append(True))

        press_2 = QtGui.QKeyEvent(
            QtCore.QEvent.Type.KeyPress,
            QtCore.Qt.Key.Key_2,
            QtCore.Qt.KeyboardModifier.NoModifier,
        )
        combo.keyPressEvent(press_2)
        self.assertEqual(combo.currentIndex(), 1)

        press_ret = QtGui.QKeyEvent(
            QtCore.QEvent.Type.KeyPress,
            QtCore.Qt.Key.Key_Return,
            QtCore.Qt.KeyboardModifier.NoModifier,
        )
        combo.keyPressEvent(press_ret)
        self.assertEqual(len(received), 1)

    def test_workflow_start_next_prev_goto_and_finish(self):
        self.dialog.classNameCombo.setCurrentText("classified")
        self.dialog.classNameOutCombo.setCurrentText("truth")
        self.dialog.featProcessedCombo.setCurrentText("processed")

        self.dialog.startButton.click()
        self.assertTrue(self.dialog.started)
        self.assertEqual(self.dialog.fidLabel.text(), "1 of 3")
        self.assertEqual(self.dialog.classifiedLabel.text(), "Forest")

        # Change class and advance (should skip already-processed index 1 -> index 2)
        self.dialog.addClassField.setText("Grass")
        self.dialog.addClassButton.click()
        self.assertEqual(self.dialog.classesCombo.currentText(), "Grass")

        with patch.object(QtWidgets.QMessageBox, 'information'):
            self.dialog.nextButton.click()
            self.assertEqual(self.dialog.fidLabel.text(), "3 of 3")
            self.assertEqual(self.dialog.classifiedLabel.text(), "Urban")

            # Prev steps back so user can review/correct previously processed features
            self.dialog.prevButton.click()
            self.assertEqual(self.dialog.fidLabel.text(), "2 of 3")
            self.dialog.prevButton.click()
            self.assertEqual(self.dialog.fidLabel.text(), "1 of 3")

            # Go To index 3
            self.dialog.goToTextField.setText("3")
            self.dialog.goToButton.click()
            self.assertEqual(self.dialog.fidLabel.text(), "3 of 3")

            # Assign selected feature(s)
            self.dialog.classesCombo.setCurrentText("Urban")
            self.dialog.assignButton.click()
            self.assertTrue(self.dialog.justAssigned)

            # Update scale with custom value (with or without '1:')
            self.dialog.scaleCombo.setCurrentText("1:2500")
            self.dialog.changeScaleButton.click()
            self.assertEqual(self.dialog.cMapScale, 2500.0)
            self.assertEqual(self.dialog.scaleCombo.currentText(), "1:2,500")
            self.assertEqual(self.canvas.map_scale, 2500.0)

            self.dialog.scaleCombo.setCurrentText("1250")
            self.dialog.changeScaleButton.click()
            self.assertEqual(self.dialog.cMapScale, 1250.0)
            self.assertEqual(self.dialog.scaleCombo.currentText(), "1:1,250")

            # Fit to Feature mode
            self.dialog.scaleCombo.setCurrentText("Fit to Feature")
            self.dialog.changeScaleButton.click()
            self.assertIsNone(self.dialog.cMapScale)

            # Next at the end should finish cleanly and reset started=False
            self.dialog.nextButton.click()
            self.assertFalse(self.dialog.started)
            self.assertTrue(self.dialog.startButton.isEnabled())
            self.assertFalse(self.dialog.nextButton.isEnabled())

    def test_scale_parsing_and_formatting(self):
        self.assertEqual(parse_scale_text("1:5,000"), 5000.0)
        self.assertEqual(parse_scale_text("2500"), 2500.0)
        self.assertEqual(parse_scale_text(" 1 : 1,250.5 "), 1250.5)
        self.assertIsNone(parse_scale_text("Fit to Feature"))
        self.assertIsNone(parse_scale_text("fit"))
        self.assertEqual(format_scale(5000.0), "1:5,000")
        self.assertEqual(format_scale(1250.5), "1:1,250.50")
        self.assertEqual(format_scale(None), "Fit to Feature")
        with self.assertRaises(ValueError):
            parse_scale_text("")
        with self.assertRaises(ValueError):
            parse_scale_text("-100")
        with self.assertRaises(ValueError):
            parse_scale_text("abc")

    def test_reject_commits_and_stops(self):
        self.dialog.classNameCombo.setCurrentText("classified")
        self.dialog.classNameOutCombo.setCurrentText("truth")
        self.dialog.featProcessedCombo.setCurrentText("processed")
        self.dialog.startButton.click()
        self.assertTrue(self.dialog.started)

        self.dialog.reject()
        self.assertFalse(self.dialog.started)
        self.assertFalse(self.layer.isEditable())

    def test_calc_error_matrix_csv_export(self):
        self.dialog.classNameCombo.setCurrentText("classified")
        self.dialog.classNameOutCombo.setCurrentText("truth")
        self.dialog.featProcessedCombo.setCurrentText("processed")
        self.dialog.startButton.click()

        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = os.path.join(tmpdir, "err_matrix.csv")
            with patch.object(
                QtWidgets.QFileDialog, 'getSaveFileName', return_value=(csv_path, 'CSV (*.csv)')
            ), patch.object(QtWidgets.QMessageBox, 'information'):
                self.dialog.calcErrMatrix()

            self.assertTrue(os.path.exists(csv_path))
            with open(csv_path, 'r', encoding='utf-8') as f:
                rows = list(csv.reader(f))
            self.assertEqual(rows[0][0], 'Overall Accuracy (%)')
            self.assertEqual(float(rows[0][1]), 100.0)

    def test_plugin_init_and_unload(self):
        plugin = ClassAccuracyMain(self.iface)
        plugin.initGui()
        self.assertEqual(len(plugin.actions), 1)
        plugin.unload()
        self.assertEqual(len(plugin.actions), 0)


if __name__ == "__main__":
    unittest.main()


