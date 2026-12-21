"""oiv bouwlaag control widget"""
import os

from qgis.PyQt import uic
import qgis.PyQt.QtCore as PQtC
import qgis.PyQt.QtWidgets as PQtW
import qgis.core as QC

from ..helpers import utils_core as UC
from ..helpers import utils_gui as UG
from ..helpers import drawing_helper as DW
from ..helpers import messages as MSG
from ..helpers import configdb_helper as CH
from ..helpers import constants as PC
from ..helpers import qt_helper as QT
from ..helpers import signal_helper as SH

FORM_CLASS, _ = uic.loadUiType(os.path.join(
    os.path.dirname(__file__), PC.PAND["bouwlaagui"]))


class oivBouwlaagWidget(PQtW.QDockWidget, FORM_CLASS):
    """create bouwlaag from BAG, copy or draw"""

    bouwlaagList = []
    snapLayerNames = DW.BLSNAPLAYERS

    def __init__(self, parent=None, bouwlaag=None, bouwlaagMax=None):
        """initialize dockwidget and connect slots and signals"""
        super(oivBouwlaagWidget, self).__init__(parent)
        self.setupUi(self)
        self.parent = parent
        self.baseWidget = parent.baseWidget
        self.canvas = parent.canvas
        self.iface = parent.iface
        self.objectId = self.parent.pand_id.text()
        self.bouwlaagList = self.parent.sortedList
        self.teken_bouwlaag.setText(str(bouwlaag) + ' t/m ' + str(bouwlaagMax))
        self.bouwlaag_min.setText(str(bouwlaag))
        self.bouwlaag_max.setText(str(bouwlaagMax))
        self.initUI()

    def initUI(self):
        self.bouwlaag_bag.clicked.connect(self.run_bag_overnemen)
        self.bouwlaag_tekenen.clicked.connect(self.run_bouwlaag_tekenen)
        self.bouwlaag_overnemen.clicked.connect(self.run_bouwlaag_overnemen)
        self.terug.clicked.connect(self.close_bouwlaag)
        self.copy.clicked.connect(self.run_select_bouwlaag)
        self.label2.setVisible(False)
        self.label3.setVisible(False)
        self.teken_bouwlaag.setEnabled(False)
        self.bouwlaag_max.setVisible(False)
        self.bouwlaag.setVisible(False)
        self.copy.setVisible(False)
        titleBar = QT.getTitleBar()
        self.setTitleBarWidget(titleBar)
        for var in vars(self):
            typeVar = type(vars(self)[var])
            if typeVar == PQtW.QCheckBox:
                vars(self)[var].setVisible(False)

    def run_bag_overnemen(self):
        """copy polygon of bag feature"""
        layerName = PC.bagpand_layername()
        if layerName is None:
            MSG.showMsgBox('nobaglayer')
            return
        iLayer = UC.getlayer_byname(layerName)
        request = QC.QgsFeatureRequest().setFilterExpression('"identificatie" = ' + "'{}'".format(self.objectId))
        ifeature = UC.featureRequest(iLayer, request)
        if ifeature:
            self.copy_bag_bouwlaag(iLayer, ifeature)

    def run_bouwlaag_overnemen(self):
        """copy floor from another floor"""
        self.label2.setVisible(True)
        self.label3.setVisible(True)
        self.bouwlaag.setVisible(True)
        for var in vars(self):
            typeVar = type(vars(self)[var])
            if typeVar == PQtW.QCheckBox:
                vars(self)[var].setVisible(True)
        # append combobox with unique existing floors
        self.bouwlagen_to_combobox()
        self.copy.setVisible(True)
        # connect signal to slot
        self.parent.selectTool.expectedLayerName = PC.PAND["bouwlaaglayername"]
        self.bouwlaag.currentIndexChanged.connect(self.set_layer_subset_bouwlaag)
        self.parent.selectTool.geomSelected.connect(self.copy_bag_bouwlaag)

    def run_bouwlaag_tekenen(self):
        """draw a floor with the basic functionality of QGIS"""
        drawTool = self.parent.drawTool
        baglayerName = PC.bagpand_layername()
        snapLayerNames = self.snapLayerNames + ([baglayerName] if baglayerName else [])
        possibleSnapFeatures = UC.get_possible_snapFeatures_bouwlaag(snapLayerNames, self.objectId)
        layer = UC.getlayer_byname(PC.PAND["bouwlaaglayername"])
        drawTool.layer = layer
        drawTool.possibleSnapFeatures = possibleSnapFeatures
        drawTool.canvas = self.canvas
        drawTool.onGeometryAdded = self.draw_feature
        drawTool.captureMode = 2
        drawTool.baseWidget = self.baseWidget
        self.canvas.setMapTool(drawTool)
        UG.set_lengte_oppervlakte_visibility(self.baseWidget, True, True, True, True)
        drawTool.parent = self

    def run_select_bouwlaag(self):
        """set selecttool as maptool"""
        self.canvas.setMapTool(self.parent.selectTool)

    def set_layer_subset_bouwlaag(self):
        """set layers substring which are a childlayer of "verdiepingen"""
        comboboxText = str(self.bouwlaag.currentText())
        if comboboxText != "":
            sub_string = "verdieping = " + str(self.bouwlaag.currentText())
            UG.set_layer_substring(sub_string)

    def copy_layers(self, parentID, newID, layer, bouwlaag):
        """select the features"""
        fields = layer.fields()
        newFeature = QC.QgsFeature()
        newFeature.initAttributes(fields.count())
        newFeature.setFields(fields)
        attrs = CH.get_layer_config(PC.PAND["configtable"], layer.name())
        foreignKey = attrs["foreign_key"]
        identifier = attrs["identifier"]
        # get features by bouwlaag ID
        it = layer.getFeatures(QC.QgsFeatureRequest().setFilterExpression(foreignKey + '=' + str(parentID)))
        for feat in it:
            newFeature.setGeometry(feat.geometry())
            if identifier:
                if str(feat[identifier]).isdigit():
                    newFeature[identifier] = int(feat[identifier])
                else:
                    newFeature[identifier] = feat[identifier]
            for fieldName in (attrs["input_label"], attrs["rotatie"], attrs["size_field"]):
                if fieldName:
                    newFeature[fieldName] = feat[fieldName]
            newFeature[foreignKey] = int(newID)
            newFeature["verdieping"] = bouwlaag
            UC.write_layer(layer, newFeature)

    def copy_selected_layers(self, ifeature, newFeatureId, bouwlaag):
        """copy related selected features"""
        bouwlaagID = ifeature["id"]
        for var in vars(self):
            typeVar = type(vars(self)[var])
            if typeVar == PQtW.QCheckBox:
                if vars(self)[var].isChecked():
                    copyLayer = UC.getlayer_byname(vars(self)[var].text())
                    self.copy_layers(bouwlaagID, newFeatureId, copyLayer, bouwlaag)

    def draw_feature(self, points, _dummy):
        """create the floor feature and save to the floors layer"""
        minVerdieping = int(self.bouwlaag_min.text())
        maxVerdieping = int(self.bouwlaag_max.text())
        layerName = PC.PAND["bouwlaaglayername"]
        layer = UC.getlayer_byname(layerName)
        foreignKey = CH.get_layer_config(PC.PAND["configtable"], layerName)["foreign_key"]
        # construct QgsFeature to save, één per verdieping, en schrijf ze in één keer weg
        childFeatures = []
        for i in range(minVerdieping, maxVerdieping + 1):
            childFeature = QC.QgsFeature()
            childFeature.setGeometry(QC.QgsGeometry.fromPolygonXY([points]))
            fields = layer.fields()
            childFeature.initAttributes(fields.count())
            childFeature.setFields(fields)
            childFeature[foreignKey] = self.objectId
            childFeature["verdieping"] = i
            childFeatures.append(childFeature)
            # block the signals of changing the comboBox to add the new floor
            self.bouwlaag.blockSignals(True)
            self.bouwlaag.clear()
            if i not in self.bouwlaagList:
                self.bouwlaagList.append(i)
        if childFeatures:
            UC.write_layer(layer, childFeatures)
        self.bouwlaagList.sort()
        self.bouwlagen_to_combobox()
        self.bouwlaag.blockSignals(False)
        self.iface.actionPan().trigger()
        # set all layers substring to the right floor
        sub_string = "verdieping = " + str(minVerdieping)
        UG.set_layer_substring(sub_string)
        if maxVerdieping != minVerdieping:
            MSG.showMsgBox('bouwlaagcreated')

    def copy_bag_bouwlaag(self, ilayer, ifeature):
        """copy the floor drom the BAG features"""
        if ilayer.name() == PC.PAND["bouwlaaglayername"] or ilayer.name() == PC.bagpand_layername():
            childFeature = QC.QgsFeature()
            layerName = PC.PAND["bouwlaaglayername"]
            # get active floor from dockwidget
            minVerdieping = int(self.bouwlaag_min.text())
            maxVerdieping = int(self.bouwlaag_max.text())
            try:
                selectedLaag = int(self.bouwlaag.currentText())
            except:
                selectedLaag = None
            layer = UC.getlayer_byname(layerName)
            # get necessary attributes from config file
            foreignKey = CH.get_layer_config(PC.PAND["configtable"], layerName)["foreign_key"]
            # construct QgsFeature to save
            for i in range(minVerdieping, maxVerdieping + 1):
                if i != selectedLaag:
                    childFeature.setGeometry(ifeature.geometry())
                    fields = layer.fields()
                    childFeature.initAttributes(fields.count())
                    childFeature.setFields(fields)
                    childFeature[foreignKey] = self.objectId
                    childFeature["verdieping"] = i
                    newFeatureId = UC.write_layer(layer, childFeature)
                    # copy also the selected layers
                    if newFeatureId is not None and ilayer.name() == PC.PAND["bouwlaaglayername"]:
                        self.copy_selected_layers(ifeature, newFeatureId, i)
                    # block the signals of changing the comboBox to add the new floor
                    self.bouwlaag.blockSignals(True)
                    self.bouwlaag.clear()
                    if i not in self.bouwlaagList:
                        self.bouwlaagList.append(i)
            self.bouwlaagList.sort()
            self.bouwlagen_to_combobox()
            self.bouwlaag.blockSignals(False)
            self.iface.actionPan().trigger()
            # set all layers substring to the right floor
            sub_string = "verdieping = " + str(minVerdieping)
            UG.set_layer_substring(sub_string)
            SH.safe_disconnect(self.parent.selectTool.geomSelected)
            if maxVerdieping >= minVerdieping:
                MSG.showMsgBox('bouwlaagcreated')
        else:
            MSG.showMsgBox('nobouwlaagselected')
            SH.safe_disconnect(self.parent.selectTool.geomSelected)
            self.baseWidget.selectTool.geomSelected.connect(self.copy_bag_bouwlaag)

    def bouwlagen_to_combobox(self):
        """add existing floors to the comboBox of the "bouwlaagdockwidget"""
        self.bouwlaag.blockSignals(True)
        self.bouwlaag.clear()
        for i in range(len(self.bouwlaagList) + 1):
            if i == 0:
                self.bouwlaag.addItem("")
            else:
                self.bouwlaag.addItem(str(self.bouwlaagList[i - 1]))
        self.bouwlaag.blockSignals(False)
        index = self.bouwlaag.findText(str(self.bouwlaag_min.text()), PQtC.Qt.MatchFixedString)
        if index >= 0:
            self.bouwlaag.setCurrentIndex(index)
        else:
            self.bouwlaag.setCurrentIndex(0)

    def close_bouwlaag(self):
        """close floor widget and return to main menu"""
        self.label2.setVisible(False)
        self.label3.setVisible(False)
        self.bouwlaag.setVisible(False)
        self.copy.setVisible(False)
        for var in vars(self):
            typeVar = type(vars(self)[var])
            if typeVar == PQtW.QCheckBox:
                vars(self)[var].setVisible(False)
        self.parent.sortedList = self.bouwlaagList
        self.parent.bouwlagen_to_combobox(self.objectId, int(self.bouwlaag_min.text()))
        UG.set_lengte_oppervlakte_visibility(self.baseWidget, False, False, False, False)
        SH.safe_disconnect(self.parent.selectTool.geomSelected, self.copy_bag_bouwlaag)
        self.parent.show_subwidget(False)
        self.close()
        self.deleteLater()
