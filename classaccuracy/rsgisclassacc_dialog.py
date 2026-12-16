# -*- coding: utf-8 -*-
"""
/***************************************************************************
 ClassAccuracyMainDialog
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

import csv
import numpy

from qgis.PyQt import QtCore, QtGui
from qgis.PyQt import QtWidgets as QW
import qgis.utils
from qgis.core import (
    NULL,
    QgsCoordinateTransform,
    QgsFeatureRequest,
    QgsProject,
    QgsVectorLayer,
    QgsVectorLayerUtils,
)

DEFAULT_MAP_SCALE = 5000.0
PRESET_MAP_SCALES = [
    "1:500",
    "1:1,000",
    "1:2,500",
    "1:5,000",
    "1:10,000",
    "1:25,000",
    "1:50,000",
    "1:100,000",
    "1:250,000",
    "Fit to Feature",
]

_DIGIT_KEY_TO_INDEX = {
    QtCore.Qt.Key.Key_1: 0,
    QtCore.Qt.Key.Key_2: 1,
    QtCore.Qt.Key.Key_3: 2,
    QtCore.Qt.Key.Key_4: 3,
    QtCore.Qt.Key.Key_5: 4,
    QtCore.Qt.Key.Key_6: 5,
    QtCore.Qt.Key.Key_7: 6,
    QtCore.Qt.Key.Key_8: 7,
    QtCore.Qt.Key.Key_9: 8,
    QtCore.Qt.Key.Key_0: 9,
}


def parse_scale_text(text):
    """Parse a user-entered map scale string (e.g. '1:5,000', '5000', or 'Fit to Feature').

    Returns a positive float scale denominator, or None for 'Fit to Feature'.
    Raises ValueError if the text cannot be parsed as a valid positive scale.
    """
    if text is None:
        raise ValueError("Scale text cannot be empty.")
    cleaned = str(text).strip()
    if not cleaned:
        raise ValueError("Scale text cannot be empty.")
    if cleaned.lower() in ("fit", "fit to feature", "auto"):
        return None
    cleaned = cleaned.replace(",", "").replace(" ", "")
    if cleaned.startswith("1:"):
        cleaned = cleaned[2:]
    scale_val = float(cleaned)
    if not numpy.isfinite(scale_val) or scale_val <= 0:
        raise ValueError("Map scale must be a positive number.")
    return scale_val


def format_scale(scale):
    """Format a map scale denominator (or None for Fit to Feature) for display."""
    if scale is None:
        return "Fit to Feature"
    if float(scale).is_integer():
        return f"1:{int(scale):,}"
    return f"1:{scale:,.2f}"


def _is_null_value(val):
    """Return True if a QGIS attribute value represents NULL/None."""
    if val is None or val == NULL:
        return True
    if hasattr(val, 'isNull') and callable(val.isNull) and val.isNull():
        return True
    return False


def normalize_class_value(val):
    """Normalize a class attribute value to a stripped string or None."""
    if _is_null_value(val):
        return None
    text = str(val).strip()
    if not text or text == 'NULL':
        return None
    return text


def is_feature_processed(val):
    """Safely determine whether a processed-flag attribute value is non-zero."""
    if _is_null_value(val):
        return False
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return val != 0
    text = str(val).strip()
    if not text or text == 'NULL':
        return False
    try:
        return int(float(text)) != 0
    except ValueError:
        return text.lower() in ('true', 'yes', 'y', 't')


def compute_error_matrix(img_classes, grd_classes, class_names):
    """Compute confusion matrix, overall accuracy, user/producer accuracies, and kappa."""
    ordered_classes = []
    seen = set()
    for cls in class_names:
        norm = normalize_class_value(cls)
        if norm is not None and norm not in seen:
            ordered_classes.append(norm)
            seen.add(norm)

    pairs = []
    skipped_count = 0
    for img_raw, grd_raw in zip(img_classes, grd_classes):
        img_cls = normalize_class_value(img_raw)
        grd_cls = normalize_class_value(grd_raw)
        if img_cls is None or grd_cls is None:
            skipped_count += 1
            continue
        for cls in (img_cls, grd_cls):
            if cls not in seen:
                ordered_classes.append(cls)
                seen.add(cls)
        pairs.append((img_cls, grd_cls))

    num_classes = len(ordered_classes)
    class_index = {cls: idx for idx, cls in enumerate(ordered_classes)}
    err_matrix = numpy.zeros((num_classes, num_classes), dtype=int)
    for img_cls, grd_cls in pairs:
        err_matrix[class_index[img_cls], class_index[grd_cls]] += 1

    total = int(numpy.sum(err_matrix))
    if total > 0:
        err_matrix_percent = (err_matrix.astype(float) / float(total)) * 100.0
    else:
        err_matrix_percent = numpy.zeros((num_classes, num_classes), dtype=float)

    producer_acc = numpy.zeros(num_classes, dtype=float)
    user_acc = numpy.zeros(num_classes, dtype=float)
    producer_acc_count = numpy.zeros(num_classes, dtype=int)
    user_acc_count = numpy.zeros(num_classes, dtype=int)
    overall_corr_count = 0

    for i in range(num_classes):
        cor_val = int(err_matrix[i, i])
        sum_row = int(numpy.sum(err_matrix[i, :]))
        sum_col = int(numpy.sum(err_matrix[:, i]))
        overall_corr_count += cor_val
        user_acc_count[i] = sum_row
        producer_acc_count[i] = sum_col
        user_acc[i] = (float(cor_val) / float(sum_row)) * 100.0 if sum_row > 0 else 0.0
        producer_acc[i] = (float(cor_val) / float(sum_col)) * 100.0 if sum_col > 0 else 0.0

    overall_acc = (float(overall_corr_count) / float(total)) * 100.0 if total > 0 else 0.0

    kappa_part_a = float(overall_corr_count) * float(numpy.sum(producer_acc_count))
    kappa_part_b = float(numpy.sum(user_acc_count.astype(float) * producer_acc_count.astype(float)))
    kappa_part_c = float(total) * float(total)
    kappa_denom = kappa_part_c - kappa_part_b
    kappa = (kappa_part_a - kappa_part_b) / kappa_denom if kappa_denom != 0.0 else 0.0

    return {
        'class_names': ordered_classes,
        'err_matrix': err_matrix,
        'err_matrix_percent': err_matrix_percent,
        'user_acc': user_acc,
        'producer_acc': producer_acc,
        'user_acc_count': user_acc_count,
        'producer_acc_count': producer_acc_count,
        'overall_corr_count': overall_corr_count,
        'overall_acc': overall_acc,
        'kappa': kappa,
        'total': total,
        'skipped_count': skipped_count,
    }


class ClassNamesQComboBox(QW.QComboBox):

    nextFeatSignal = QtCore.pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setEditable(False)

    def keyPressEvent(self, event):
        key = event.key()
        if key in _DIGIT_KEY_TO_INDEX:
            idx = _DIGIT_KEY_TO_INDEX[key]
            if idx < self.count():
                self.setCurrentIndex(idx)
        elif key in (QtCore.Qt.Key.Key_Return, QtCore.Qt.Key.Key_Enter):
            self.nextFeatSignal.emit()
        else:
            super().keyPressEvent(event)


class ClassAccuracyMainDialog(QW.QDialog):

    def __init__(self, parent=None, iface=None):
        """Constructor."""
        super().__init__(parent)
        self.iface = iface
        self.resize(320, 240)
        self.setWindowTitle("Accuracy Assessment Tool")

        self.mainLayout = QW.QVBoxLayout()

        self.guiLabelStep1 = QW.QLabel("1. Select a Vector Layer:")
        self.mainLayout.addWidget(self.guiLabelStep1)

        self.availLayersCombo = QW.QComboBox()
        self.availLayersCombo.currentIndexChanged.connect(self.populateLayerInfo)
        self.mainLayout.addWidget(self.availLayersCombo)

        self.guiLabelStep2 = QW.QLabel("2. Select Columns:")
        self.mainLayout.addWidget(self.guiLabelStep2)

        self.classNameComboLabel = QW.QLabel("Classified Column:")
        self.classNameCombo = QW.QComboBox()
        self.classNameLayout = QW.QHBoxLayout()
        self.classNameLayout.addWidget(self.classNameComboLabel)
        self.classNameLayout.addWidget(self.classNameCombo)
        self.mainLayout.addLayout(self.classNameLayout)

        self.classNameOutComboLabel = QW.QLabel("Output Column:")
        self.classNameOutCombo = QW.QComboBox()
        self.classNameOutLayout = QW.QHBoxLayout()
        self.classNameOutLayout.addWidget(self.classNameOutComboLabel)
        self.classNameOutLayout.addWidget(self.classNameOutCombo)
        self.mainLayout.addLayout(self.classNameOutLayout)

        self.featProcessedComboLabel = QW.QLabel("Processed Column:")
        self.featProcessedCombo = QW.QComboBox()
        self.featProcessedLayout = QW.QHBoxLayout()
        self.featProcessedLayout.addWidget(self.featProcessedComboLabel)
        self.featProcessedLayout.addWidget(self.featProcessedCombo)
        self.mainLayout.addLayout(self.featProcessedLayout)

        self.visitProcessedCheckBox = QW.QCheckBox("Visit Processed Points")
        self.visitProcessedCheckBox.setCheckState(QtCore.Qt.CheckState.Unchecked)
        self.visitProcessedLayout = QW.QHBoxLayout()
        self.visitProcessedLayout.addWidget(self.visitProcessedCheckBox)
        self.mainLayout.addLayout(self.visitProcessedLayout)

        self.guiLabelStep3 = QW.QLabel("3. Press Start when ready:")
        self.mainLayout.addWidget(self.guiLabelStep3)

        self.startButton = QW.QPushButton("Start", self)
        self.startButton.setDefault(True)
        self.startButton.clicked.connect(self.startProcessing)

        self.finishButton = QW.QPushButton("Finish", self)
        self.finishButton.clicked.connect(self.reject)

        self.mainButtonLayout = QW.QHBoxLayout()
        self.mainButtonLayout.addWidget(self.finishButton)
        self.mainButtonLayout.addWidget(self.startButton)
        self.mainLayout.addLayout(self.mainButtonLayout)

        self.guiLabelStep4 = QW.QLabel("4. Go through the features (Press Return for Next):")
        self.mainLayout.addWidget(self.guiLabelStep4)

        self.nextButton = QW.QPushButton("Next", self)
        self.nextButton.clicked.connect(self.nextFeat)
        self.nextButton.setDisabled(True)

        self.prevButton = QW.QPushButton("Prev", self)
        self.prevButton.clicked.connect(self.prevFeat)
        self.prevButton.setDisabled(True)

        self.ctrlButtonLayout = QW.QHBoxLayout()
        self.ctrlButtonLayout.addWidget(self.prevButton)
        self.ctrlButtonLayout.addWidget(self.nextButton)
        self.mainLayout.addLayout(self.ctrlButtonLayout)

        self.assignButton = QW.QPushButton("Assign", self)
        self.assignButton.clicked.connect(self.assignFeats)
        self.assignButton.setDisabled(True)
        self.assignButtonLayout = QW.QHBoxLayout()
        self.assignButtonLayout.addWidget(self.assignButton)
        self.mainLayout.addLayout(self.assignButtonLayout)

        self.guiLabelStep4b = QW.QLabel("4. Or go direct to a feature (index starts at 1):")
        self.mainLayout.addWidget(self.guiLabelStep4b)
        self.goToLabel = QW.QLabel("Go to Feature (Index):")
        self.goToTextField = QW.QLineEdit()
        self.goToTextField.setValidator(QtGui.QIntValidator(1, 2147483647, self))
        self.goToTextField.setDisabled(True)
        self.goToButton = QW.QPushButton("Go To", self)
        self.goToButton.clicked.connect(self.goToFeat)
        self.goToButton.setDisabled(True)
        self.goToLayout = QW.QHBoxLayout()
        self.goToLayout.addWidget(self.goToLabel)
        self.goToLayout.addWidget(self.goToTextField)
        self.goToLayout.addWidget(self.goToButton)
        self.mainLayout.addLayout(self.goToLayout)

        self.guiLabelStep5 = QW.QLabel("5. Change class if incorrect:")
        self.mainLayout.addWidget(self.guiLabelStep5)

        self.fidLabel = QW.QLabel()
        self.fidLabel.setDisabled(True)
        self.classifiedLabel = QW.QLabel()
        self.classifiedLabel.setDisabled(True)
        self.classesCombo = ClassNamesQComboBox()
        self.classesCombo.setDisabled(True)
        self.classesCombo.nextFeatSignal.connect(self.nextFeat)

        self.classesInfoLayout = QW.QHBoxLayout()
        self.classesInfoLayout.addWidget(self.fidLabel)
        self.classesInfoLayout.addWidget(self.classifiedLabel)
        self.classesInfoLayout.addWidget(self.classesCombo)
        self.mainLayout.addLayout(self.classesInfoLayout)

        self.guiLabelStep6 = QW.QLabel("6. Add extra classes to the list:")
        self.mainLayout.addWidget(self.guiLabelStep6)

        self.addClassLabel = QW.QLabel("Class Name:")
        self.addClassField = QW.QLineEdit()
        self.addClassField.setDisabled(True)
        self.addClassButton = QW.QPushButton("Add", self)
        self.addClassButton.clicked.connect(self.addClassName)
        self.addClassButton.setDisabled(True)
        self.addClassLayout = QW.QHBoxLayout()
        self.addClassLayout.addWidget(self.addClassLabel)
        self.addClassLayout.addWidget(self.addClassField)
        self.addClassLayout.addWidget(self.addClassButton)
        self.mainLayout.addLayout(self.addClassLayout)

        self.guiLabelStep7 = QW.QLabel("7. Map Scale (select or type, e.g. 1:5000):")
        self.mainLayout.addWidget(self.guiLabelStep7)

        self.cMapScale = DEFAULT_MAP_SCALE

        self.scaleCombo = QW.QComboBox()
        self.scaleCombo.setEditable(True)
        self.scaleCombo.setInsertPolicy(QW.QComboBox.InsertPolicy.NoInsert)
        self.scaleCombo.addItems(PRESET_MAP_SCALES)
        self.scaleCombo.setCurrentText(format_scale(self.cMapScale))
        self.scaleCombo.setToolTip(
            "Select a map scale from the dropdown or enter a custom scale "
            "(e.g. '1:2500' or '2500'), or 'Fit to Feature'."
        )
        if self.scaleCombo.lineEdit() is not None:
            self.scaleCombo.lineEdit().setPlaceholderText("e.g. 1:5000 or 5000")
            self.scaleCombo.lineEdit().returnPressed.connect(self.updateScale)
        self.scaleCombo.activated.connect(self.updateScale)

        self.changeScaleButton = QW.QPushButton("Apply", self)
        self.changeScaleButton.clicked.connect(self.updateScale)
        self.changeScaleButton.setDisabled(True)
        self.scaleLayout = QW.QHBoxLayout()
        self.scaleLayout.addWidget(self.scaleCombo)
        self.scaleLayout.addWidget(self.changeScaleButton)
        self.mainLayout.addLayout(self.scaleLayout)

        self.guiLabelStep8 = QW.QLabel("8. Produce Error Matrix:")
        self.mainLayout.addWidget(self.guiLabelStep8)

        self.calcErrorMatrixButton = QW.QPushButton("Calc Error Matrix", self)
        self.calcErrorMatrixButton.clicked.connect(self.calcErrMatrix)
        self.calcErrorMatrixButton.setDisabled(True)
        self.mainLayout.addWidget(self.calcErrorMatrixButton)

        self.setLayout(self.mainLayout)

        self.started = False
        self.justAssigned = False
        self.featLayer = None
        self.featureIds = []
        self.classNamesList = []
        self.cFeatN = 0
        self.numFeats = 0
        self.cFeat = None
        self.onlyGoToUnProcessedFeats = True
        self.selectedClassFieldIdx = -1
        self.selectedClassFieldName = ""
        self.selectedClassFieldOutIdx = -1
        self.selectedClassOutFieldName = ""
        self.selectedFeatProcessedFieldIdx = -1
        self.selectedFeatProcessedFieldName = ""

    def _getIface(self):
        if self.iface is not None:
            return self.iface
        return qgis.utils.iface

    def _getMapCanvas(self):
        iface = self._getIface()
        if iface is None:
            return None
        return iface.mapCanvas()

    def _getVectorLayers(self):
        layers = list(QgsProject.instance().mapLayers().values())
        if not layers:
            mCanvas = self._getMapCanvas()
            if mCanvas is not None:
                layers = list(mCanvas.layers())
        return [layer for layer in layers if isinstance(layer, QgsVectorLayer)]

    def _getSelectedLayer(self):
        layer_id = self.availLayersCombo.currentData()
        selected_name = self.availLayersCombo.currentText()
        for layer in self._getVectorLayers():
            if layer_id is not None and layer.id() == layer_id:
                return layer
            if layer_id is None and layer.name() == selected_name:
                return layer
        return None

    def _setRunningState(self, running):
        """Enable or disable controls based on whether a review session is active."""
        self.startButton.setEnabled(not running)
        self.availLayersCombo.setEnabled(not running)
        self.classNameCombo.setEnabled(not running)
        self.classNameOutCombo.setEnabled(not running)
        self.featProcessedCombo.setEnabled(not running)
        self.visitProcessedCheckBox.setEnabled(not running)

        self.nextButton.setEnabled(running)
        self.prevButton.setEnabled(running)
        self.assignButton.setEnabled(running)
        self.classifiedLabel.setEnabled(running)
        self.fidLabel.setEnabled(running)
        self.classesCombo.setEnabled(running)
        self.goToButton.setEnabled(running)
        self.goToTextField.setEnabled(running)
        self.changeScaleButton.setEnabled(running)
        self.addClassButton.setEnabled(running)
        self.addClassField.setEnabled(running)

        if running:
            self.nextButton.setDefault(True)
            self.calcErrorMatrixButton.setEnabled(True)
        else:
            self.startButton.setDefault(True)
            self.calcErrorMatrixButton.setEnabled(self.featLayer is not None)

    def _commitLayerChanges(self, restart_editing=False):
        """Commit pending edits and report any provider errors."""
        if self.featLayer is None:
            return True
        if self.featLayer.isEditable():
            if not self.featLayer.commitChanges():
                errors = "\n".join(self.featLayer.commitErrors())
                QW.QMessageBox.warning(
                    self,
                    "Save Error",
                    f"Could not save changes to layer '{self.featLayer.name()}':\n{errors}",
                )
                return False
        if restart_editing and not self.featLayer.isEditable():
            if not self.featLayer.startEditing():
                QW.QMessageBox.warning(
                    self,
                    "Edit Error",
                    f"Could not reopen editing on layer '{self.featLayer.name()}'.",
                )
                return False
        return True

    def _zoomToSelected(self):
        """Zoom the map canvas to the currently selected feature(s) at the configured scale."""
        mCanvas = self._getMapCanvas()
        if mCanvas is None or self.featLayer is None:
            return
        if self.featLayer.selectedFeatureCount() == 0:
            return
        box = self.featLayer.boundingBoxOfSelected()
        if box is None or box.isNull():
            return
        layer_crs = self.featLayer.crs()
        dest_crs = mCanvas.mapSettings().destinationCrs()
        if layer_crs.isValid() and dest_crs.isValid() and layer_crs != dest_crs:
            transform = QgsCoordinateTransform(layer_crs, dest_crs, QgsProject.instance())
            box = transform.transformBoundingBox(box)

        if self.cMapScale is None:
            width = box.width()
            height = box.height()
            if width > 0 or height > 0:
                margin = max(width, height) * 0.1
                mCanvas.setExtent(box.buffered(margin))
            else:
                if hasattr(mCanvas, 'scale') and mCanvas.scale() <= 0:
                    mCanvas.setExtent(box.buffered(0.01))
                mCanvas.setCenter(box.center())
                mCanvas.zoomScale(DEFAULT_MAP_SCALE)
        else:
            if hasattr(mCanvas, 'scale') and mCanvas.scale() <= 0:
                mCanvas.setExtent(box.buffered(0.01))
            mCanvas.setCenter(box.center())
            mCanvas.zoomScale(self.cMapScale)
        mCanvas.refresh()

    def _ensureClassInCombo(self, class_name):
        """Ensure class_name is present in classNamesList and classesCombo, returning its index."""
        if class_name not in self.classNamesList:
            self.classNamesList.append(class_name)
            self.classesCombo.addItem(class_name)
        return self.classNamesList.index(class_name)

    def _loadFeatureAtIndex(self, idx):
        """Select and display the feature at positional index idx."""
        if idx < 0 or idx >= len(self.featureIds):
            return False
        feat = self.featLayer.getFeature(self.featureIds[idx])
        if not feat.isValid():
            return False

        self.cFeatN = idx
        self.cFeat = feat
        self.featLayer.selectByIds([feat.id()])
        self.fidLabel.setText(f"{idx + 1} of {self.numFeats}")

        c_class_name = normalize_class_value(feat[self.selectedClassFieldIdx])
        self.classifiedLabel.setText(c_class_name if c_class_name is not None else "NULL")

        out_class_name = normalize_class_value(feat[self.selectedClassFieldOutIdx])
        target_class = out_class_name if out_class_name is not None else c_class_name
        if target_class is not None:
            target_idx = self._ensureClassInCombo(target_class)
            self.classesCombo.setCurrentIndex(target_idx)
        elif self.classesCombo.count() > 0:
            self.classesCombo.setCurrentIndex(0)

        self._zoomToSelected()
        return True

    def _findNextIndex(self, start_idx, step=1):
        """Find the next valid feature index from start_idx moving by step (+1 or -1)."""
        idx = start_idx
        while 0 <= idx < len(self.featureIds):
            if not self.onlyGoToUnProcessedFeats:
                return idx
            feat = self.featLayer.getFeature(self.featureIds[idx])
            if feat.isValid() and not is_feature_processed(feat[self.selectedFeatProcessedFieldIdx]):
                return idx
            idx += step
        return None

    def _saveCurrentFeature(self):
        """Save the currently selected output class and processed flag for cFeat."""
        if self.cFeat is None or self.featLayer is None:
            return False
        selected_out_class = self.classesCombo.currentText()
        self.featLayer.changeAttributeValue(
            self.cFeat.id(), self.selectedClassFieldOutIdx, selected_out_class
        )
        self.featLayer.changeAttributeValue(
            self.cFeat.id(), self.selectedFeatProcessedFieldIdx, 1
        )
        ok = self._commitLayerChanges(restart_editing=True)
        self.featLayer.selectByIds([])
        return ok

    def populateLayers(self):
        """Initialise vector layers list."""
        self.availLayersCombo.blockSignals(True)
        self.availLayersCombo.clear()
        self.classNameCombo.clear()
        self.classNameOutCombo.clear()
        self.featProcessedCombo.clear()

        for layer in self._getVectorLayers():
            self.availLayersCombo.addItem(str(layer.name()), layer.id())

        self.availLayersCombo.blockSignals(False)
        self.populateLayerInfo(self.availLayersCombo.currentIndex())

    def populateLayerInfo(self, _index=None):
        """Populate column combos from the selected vector layer."""
        self.classNameCombo.clear()
        self.classNameOutCombo.clear()
        self.featProcessedCombo.clear()

        layer = self._getSelectedLayer()
        if layer is None:
            return

        seen_names = set()
        layer_fields = layer.fields()
        for i in range(layer_fields.size()):
            field_name = str(layer_fields.field(i).name())
            if field_name not in seen_names:
                self.classNameCombo.addItem(field_name)
                self.classNameOutCombo.addItem(field_name)
                self.featProcessedCombo.addItem(field_name)
                seen_names.add(field_name)

    def startProcessing(self):
        """Start an accuracy assessment review session."""
        if self.started:
            return

        layer = self._getSelectedLayer()
        if layer is None:
            QW.QMessageBox.warning(
                self, "No Layer Selected", "Please select a valid vector layer."
            )
            return

        self.featLayer = layer
        self.selectedClassFieldName = self.classNameCombo.currentText()
        self.selectedClassOutFieldName = self.classNameOutCombo.currentText()
        self.selectedFeatProcessedFieldName = self.featProcessedCombo.currentText()

        fields = self.featLayer.fields()
        self.selectedClassFieldIdx = fields.indexFromName(self.selectedClassFieldName)
        self.selectedClassFieldOutIdx = fields.indexFromName(self.selectedClassOutFieldName)
        self.selectedFeatProcessedFieldIdx = fields.indexFromName(self.selectedFeatProcessedFieldName)

        if (
            self.selectedClassFieldIdx < 0
            or self.selectedClassFieldOutIdx < 0
            or self.selectedFeatProcessedFieldIdx < 0
        ):
            QW.QMessageBox.warning(
                self,
                "Invalid Columns",
                "Please select valid Classified, Output, and Processed columns.",
            )
            return

        mCanvas = self._getMapCanvas()
        if mCanvas is not None:
            mCanvas.setSelectionColor(QtGui.QColor("yellow"))

        self.onlyGoToUnProcessedFeats = (
            self.visitProcessedCheckBox.checkState() != QtCore.Qt.CheckState.Checked
        )

        # Collect unique class labels in deterministic order
        self.classNamesList = []
        seen_classes = set()
        class_values, _ = QgsVectorLayerUtils.getValues(
            self.featLayer, self.selectedClassFieldName
        )
        out_values, _ = QgsVectorLayerUtils.getValues(
            self.featLayer, self.selectedClassOutFieldName
        )
        for val in list(class_values) + list(out_values):
            norm = normalize_class_value(val)
            if norm is not None and norm not in seen_classes:
                self.classNamesList.append(norm)
                seen_classes.add(norm)

        self.classesCombo.clear()
        for class_name in self.classNamesList:
            self.classesCombo.addItem(class_name)

        req = QgsFeatureRequest().setFlags(QgsFeatureRequest.Flag.NoGeometry).setSubsetOfAttributes([])
        self.featureIds = [feat.id() for feat in self.featLayer.getFeatures(req)]
        self.numFeats = len(self.featureIds)

        if self.numFeats == 0:
            QW.QMessageBox.information(
                self, "No Features", "The selected layer contains no features."
            )
            self._setRunningState(False)
            return

        self.featLayer.selectByIds([])
        first_idx = self._findNextIndex(0, step=1)
        if first_idx is None:
            QW.QMessageBox.information(
                self,
                "All Features Processed",
                "All features in this layer are already marked as processed.",
            )
            self._setRunningState(False)
            return

        if not self.featLayer.isEditable() and not self.featLayer.startEditing():
            QW.QMessageBox.warning(
                self,
                "Read-Only Layer",
                f"Could not start editing on layer '{self.featLayer.name()}'.",
            )
            return

        if not self._applyScaleFromCombo():
            return

        self.started = True
        self.justAssigned = False
        self._setRunningState(True)
        self._loadFeatureAtIndex(first_idx)
        self.classesCombo.setFocus()

    def nextFeat(self):
        """Save current feature (unless just assigned) and advance to the next feature."""
        if not self.started:
            return

        if not self.justAssigned:
            if not self._saveCurrentFeature():
                return
        else:
            self.featLayer.selectByIds([])
        self.justAssigned = False

        next_idx = self._findNextIndex(self.cFeatN + 1, step=1)
        if next_idx is not None:
            self._loadFeatureAtIndex(next_idx)
        else:
            self.finishProcessing()
            QW.QMessageBox.information(
                self, "Review Complete", "Reached the end of the features."
            )

    def prevFeat(self):
        """Move to the previous feature."""
        if not self.started:
            return
        self.justAssigned = False
        if self.cFeatN > 0:
            self._loadFeatureAtIndex(self.cFeatN - 1)

    def assignFeats(self):
        """Assign the selected output class to all currently selected map features."""
        if not self.started or self.featLayer is None:
            return
        selected_out_class = self.classesCombo.currentText()
        sel_feats = self.featLayer.selectedFeatures()
        if not sel_feats:
            return

        for sel_feat in sel_feats:
            self.featLayer.changeAttributeValue(
                sel_feat.id(), self.selectedClassFieldOutIdx, selected_out_class
            )
            self.featLayer.changeAttributeValue(
                sel_feat.id(), self.selectedFeatProcessedFieldIdx, 1
            )

        if not self._commitLayerChanges(restart_editing=True):
            return

        self.justAssigned = True
        self._loadFeatureAtIndex(self.cFeatN)

    def goToFeat(self):
        """Jump directly to the 1-based feature index entered by the user."""
        if not self.started or not self.featureIds:
            return

        text = self.goToTextField.text().strip()
        try:
            target_idx = int(text) - 1
        except ValueError:
            QW.QMessageBox.warning(
                self, "Invalid Index", "Please enter a valid integer feature index."
            )
            return

        if target_idx < 0:
            target_idx = 0
        elif target_idx >= self.numFeats:
            target_idx = self.numFeats - 1

        self.justAssigned = False
        self._loadFeatureAtIndex(target_idx)
        self.classesCombo.setFocus()

    def addClassName(self):
        """Add a new class name to the combo box and select it."""
        if not self.started:
            return
        class_name_tmp = self.addClassField.text().strip()
        if class_name_tmp:
            idx = self._ensureClassInCombo(class_name_tmp)
            self.classesCombo.setCurrentIndex(idx)
            self.addClassField.clear()
        self.classesCombo.setFocus()

    def _applyScaleFromCombo(self):
        """Parse and store the scale currently shown in scaleCombo."""
        text = self.scaleCombo.currentText()
        try:
            scale_val = parse_scale_text(text)
        except ValueError:
            QW.QMessageBox.warning(
                self,
                "Invalid Scale",
                "Please enter a valid positive map scale (e.g. '1:5000' or '5000'), "
                "or select 'Fit to Feature'.",
            )
            return False

        self.cMapScale = scale_val
        self.scaleCombo.setCurrentText(format_scale(scale_val))
        return True

    def updateScale(self, _index=None):
        """Update the map scale from the dropdown/text entry and refresh map extent."""
        if not self._applyScaleFromCombo():
            return
        if self.started:
            self._zoomToSelected()
            self.classesCombo.setFocus()

    def finishProcessing(self):
        """Commit edits and end the active review session."""
        if self.started and self.featLayer is not None:
            self._commitLayerChanges(restart_editing=False)
            self.featLayer.selectByIds([])
        self.started = False
        self.justAssigned = False
        self._setRunningState(False)

    def reject(self):
        """Ensure any active editing session is finished when dialog is closed or escaped."""
        self.finishProcessing()
        super().reject()

    def closeEvent(self, event):
        """Ensure any active editing session is finished when window is closed."""
        self.finishProcessing()
        super().closeEvent(event)

    def calcErrMatrix(self):
        """Compute error matrix statistics and export them to a CSV file."""
        self.finishProcessing()
        if self.featLayer is None:
            return

        out_csv_path, _ = QW.QFileDialog.getSaveFileName(
            self, 'Save Error Matrix CSV', '', 'CSV (*.csv)'
        )
        if not out_csv_path:
            return

        img_values, img_ok = QgsVectorLayerUtils.getValues(
            self.featLayer, self.selectedClassFieldName
        )
        grd_values, grd_ok = QgsVectorLayerUtils.getValues(
            self.featLayer, self.selectedClassOutFieldName
        )
        if not img_ok or not grd_ok:
            QW.QMessageBox.warning(
                self,
                "Error Matrix",
                "Failed to read attribute values from the selected layer.",
            )
            return

        stats = compute_error_matrix(img_values, grd_values, self.classNamesList)
        if stats['total'] == 0:
            QW.QMessageBox.warning(
                self,
                "Error Matrix",
                "No features with valid classified and output class values were found.",
            )
            return

        class_names = stats['class_names']
        num_classes = len(class_names)
        err_matrix = stats['err_matrix']
        err_matrix_percent = stats['err_matrix_percent']
        user_acc = stats['user_acc']
        producer_acc = stats['producer_acc']
        user_acc_count = stats['user_acc_count']
        producer_acc_count = stats['producer_acc_count']
        overall_corr_count = stats['overall_corr_count']
        overall_acc = stats['overall_acc']
        kappa = stats['kappa']

        with open(out_csv_path, 'w', newline='', encoding='utf-8') as csvfile:
            acc_writer = csv.writer(csvfile)

            acc_writer.writerow(['Overall Accuracy (%)', round(overall_acc, 2)])
            acc_writer.writerow(['kappa', round(kappa, 2)])

            acc_writer.writerow([])
            acc_writer.writerow(['Counts:'])

            col_names = [' '] + list(class_names) + ['User']
            acc_writer.writerow(col_names)

            for i in range(num_classes):
                row = [class_names[i]]
                for j in range(num_classes):
                    row.append(int(err_matrix[i, j]))
                row.append(int(user_acc_count[i]))
                acc_writer.writerow(row)

            prod_row = ['Producer'] + [int(producer_acc_count[i]) for i in range(num_classes)]
            prod_row.append(int(overall_corr_count))
            acc_writer.writerow(prod_row)

            acc_writer.writerow([])
            acc_writer.writerow(['Percentage:'])

            col_names_pct = [' '] + list(class_names) + ['User (%)']
            acc_writer.writerow(col_names_pct)

            for i in range(num_classes):
                row = [class_names[i]]
                for j in range(num_classes):
                    row.append(round(float(err_matrix_percent[i, j]), 2))
                row.append(round(float(user_acc[i]), 2))
                acc_writer.writerow(row)

            prod_row_pct = ['Producer (%)'] + [
                round(float(producer_acc[i]), 2) for i in range(num_classes)
            ]
            prod_row_pct.append(round(float(overall_acc), 2))
            acc_writer.writerow(prod_row_pct)

        if stats['skipped_count'] > 0:
            QW.QMessageBox.information(
                self,
                "Error Matrix Saved",
                f"Saved error matrix for {stats['total']} features "
                f"({stats['skipped_count']} unprocessed/NULL features skipped).",
            )


