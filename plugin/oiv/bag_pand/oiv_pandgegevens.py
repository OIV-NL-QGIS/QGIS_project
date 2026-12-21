"""control pand to draw upon"""
import os

from qgis.PyQt import uic
import qgis.PyQt.QtCore as PQtC
import qgis.PyQt.QtWidgets as PQtW
import qgis.core as QC
from qgis.gui import QgsMessageBar

from ..helpers import utils_core as UC
from ..helpers import utils_gui as UG
from ..tools import query_bag as QB
from ..tools import stackwidget as SW
from ..tools import print as PR
from ..helpers import messages as MSG
from ..helpers import configdb_helper as CH
from ..helpers import qt_helper as QT
from ..helpers import constants as PC
from ..werkvoorraad import oiv_werkvoorraad as OWW
from ..helpers import rubberband_helper as RH

from .oiv_bouwlaag import oivBouwlaagWidget
from .oiv_tekenen import oivTekenWidget
from .oiv_import_file import oivImportFileWidget
from ..helpers import signal_helper as SH

FORM_CLASS, _ = uic.loadUiType(os.path.join(
    os.path.dirname(__file__), PC.PAND["pandui"]))


class oivPandWidget(PQtW.QDockWidget, FORM_CLASS):

    sortedList = []
    pandId = ''
    printCoverageLayer = None

    def __init__(self, parent=None, objectId=None):
        super(oivPandWidget, self).__init__(parent)
        self.setupUi(self)
        self.baseWidget = parent
        self.iface = parent.iface
        self.canvas = parent.canvas
        self.selectTool = parent.selectTool
        self.polygonSelectTool = parent.polygonSelectTool
        self.pointTool = parent.pointTool
        self.drawTool = parent.drawTool
        self.moveTool = parent.moveTool
        self.identifyTool = parent.identifyTool
        self.initActions()

    def initUI(self):
        """fill the lineedits with values"""
        self.pandId = self.pand_id.text()
        self.baseobjectFrame.setVisible(True)
        self.addobjectFrame.setVisible(False)
        self.bouwlagen_to_combobox(self.pandId, None)
        self.check_werkvoorraad()

    def initActions(self):
        """connect the buttons to their actions"""     
        self.bouwlaag_draw.clicked.connect(self.run_tekenen)
        self.addbutton.clicked.connect(self.bouwlaag_toevoegen)
        self.comboBox.currentIndexChanged.connect(self.set_layer_subset_bouwlaag)
        self.bouwlaag_info.clicked.connect(self.run_bouwlaag_bewerken)
        self.bouwlaag_bag.clicked.connect(self.openBagviewer)
        self.bouwlaag_delete.clicked.connect(self.run_delete)
        self.bouwlaag_inventory.clicked.connect(self.run_werkvoorraad)
        self.bouwlaag_print.clicked.connect(self.run_print)
        self.bouwlaag_move_rotate.clicked.connect(self.run_move_rotate_tool)

    def bouwlaag_toevoegen(self):
        self.baseWidget.done.setVisible(False)
        self.baseWidget.done_png.setVisible(False)
        self.baseobjectFrame.setVisible(False)
        self.addobjectFrame.setVisible(True)
        self.bouwlaag_add.clicked.connect(self.run_bouwlaag)
        self.import_drawing.clicked.connect(self.run_import)
        self.georeferencer.clicked.connect(self.open_georeferencer)
        self.terug_add.clicked.connect(self.bouwlaag_toevoegen_sluiten)

    def bouwlaag_toevoegen_sluiten(self):
        self.baseWidget.done.setVisible(True)
        self.baseWidget.done_png.setVisible(True)
        self.baseobjectFrame.setVisible(True)
        self.addobjectFrame.setVisible(False)
        self.bouwlaag_add.clicked.disconnect(self.run_bouwlaag)
        self.import_drawing.clicked.disconnect(self.run_import)
        self.georeferencer.clicked.disconnect(self.open_georeferencer)
        self.terug_add.clicked.disconnect(self.bouwlaag_toevoegen_sluiten)

    def open_georeferencer(self):
        self.iface.mainWindow().findChildren(PQtW.QAction, 'mActionShowGeoreferencer')[0].trigger()

    def show_subwidget(self, show, widget=None):
        if show:
            self.baseWidget.tabWidget.setTabVisible(PC.TAB_VERDIEPING, False)
            self.baseWidget.tabWidget.addTab(widget, '')
            self.baseWidget.tabWidget.setCurrentIndex(PC.TAB_SUB)
        else:
            self.baseWidget.tabWidget.setTabVisible(PC.TAB_VERDIEPING, True)
            self.baseWidget.tabWidget.setCurrentIndex(PC.TAB_VERDIEPING)
            self.baseWidget.tabWidget.removeTab(PC.TAB_SUB)

    def run_edit_bouwlagen(self, ilayer, ifeature):
        """edit attribute form of floor feature"""
        stackWidget = SW.oivStackWidget(self)
        self.show_subwidget(True, stackWidget)
        #stackWidget.parentWidget = self
        stackWidget.done_btn = True
        stackWidget.parentWidth = self.width()
        stackWidget.open_feature_form(ilayer, ifeature)

    def bouwlagen_to_combobox(self, objectId, actieveBouwlaag):
        """fill combobox with existing floors"""
        runLayer = PC.PAND["bouwlaaglayername"]
        tempLayer = UC.getlayer_byname(runLayer)
        objectId = self.pand_id.text()
        foreignKey = CH.get_layer_config(PC.PAND["configtable"], runLayer)["foreign_key"]
        tempLayer.setSubsetString('')
        #request all existing floors of object feature
        request = QC.QgsFeatureRequest().setFilterExpression(foreignKey + " = '" + str(objectId) + "'")
        tempFeatureIt = tempLayer.getFeatures(request)
        #create unique list of existing floors and sort it from small to big
        bouwlaagList = [it["verdieping"] for it in tempFeatureIt]
        self.sortedList = UC.create_unique_sorted_list(bouwlaagList)
        #block signal of combobox to add existing floors
        self.comboBox.blockSignals(True)
        self.comboBox.clear()
        for bouwlaag in reversed(self.sortedList):
            self.comboBox.addItem(str(bouwlaag))
        #if there are existing floors "tekenen" can be enabled
        if self.sortedList:
            self.existing_bouwlagen(True)
            if actieveBouwlaag is None:
                actieveBouwlaag = min(reversed(self.sortedList), key=abs)
        else:
            self.existing_bouwlagen(False)
            actieveBouwlaag = 0
        self.comboBox.blockSignals(False)
        #set substring of childlayers
        subString = "verdieping = " + str(actieveBouwlaag)
        UG.set_layer_substring(subString)
        index = self.comboBox.findText(str(actieveBouwlaag), PQtC.Qt.MatchFixedString)
        if index >= 0:
            self.comboBox.setCurrentIndex(index)
        self.baseWidget.statusregelBouwlaag.setText('U tekent op Verdieping: ' + self.comboBox.currentText())
        self.iface.actionPan().trigger()

    def existing_bouwlagen(self, existing):
        self.bouwlaag_info.setEnabled(existing)
        self.bouwlaag_delete.setEnabled(existing)
        self.bouwlaag_draw.setEnabled(existing)
        self.bouwlaag_inventory.setEnabled(existing)
        self.bouwlaag_print.setEnabled(existing)

    def set_layer_subset_bouwlaag(self):
        """if index of combobox has changed set cql filter of childlayers"""
        subString = "verdieping = " + str(self.comboBox.currentText())
        self.baseWidget.statusregelBouwlaag.setText('U tekent op Verdieping: ' + str(self.comboBox.currentText()))
        UG.set_layer_substring(subString)

    #select bouwlaag on canvas to edit the atrribute form
    def run_bouwlaag_bewerken(self):
        runLayer = PC.PAND["bouwlaaglayername"]
        iLayer = UC.getlayer_byname(runLayer)
        objectId = self.pand_id.text()
        foreignKey = CH.get_layer_config(PC.PAND["configtable"], runLayer)["foreign_key"]
        request = QC.QgsFeatureRequest().setFilterExpression(foreignKey + " = '" + str(objectId) + "'")
        ifeature = UC.featureRequest(iLayer, request)
        if ifeature:
            self.run_edit_bouwlagen(iLayer, ifeature)

    #add new floor
    def run_bouwlaag(self):
        while True:
            verdieping, verdiepingMax, ok = BouwlaagDialog.getBouwlagen()
            if (verdiepingMax >= verdieping and ok is True):
                # Controleer of verdieping al bestaat
                verdiepingen = self.check_verdieping_exists(verdieping, verdiepingMax)
                if verdiepingen:
                    verdiepingenStr = ', '.join(map(str, verdiepingen)) + '\n\nWilt u evengoed doorgaan?'
                    reply = MSG.showMsgBox('verdieping_bestaat_al', verdiepingenStr)
                    if not reply:
                        continue
                bouwlaagwidget = oivBouwlaagWidget(self, verdieping, verdiepingMax)
                subString = "verdieping = " + str(verdieping)
                UG.set_layer_substring(subString)
                self.show_subwidget(True, bouwlaagwidget)
                break
            elif verdiepingMax < verdieping:
                MSG.showMsgBox('bouwlaagvolgorde')
            elif ok is False:
                break

    def check_verdieping_exists(self, verdieping, verdiepingMax):
        """controleer welke verdiepingen al bestaan binnen opgegeven bereik"""
        runLayer = PC.PAND["bouwlaaglayername"]
        layer = UC.getlayer_byname(runLayer)
        objectId = self.pand_id.text()
        foreignKey = CH.get_layer_config(PC.PAND["configtable"], runLayer)["foreign_key"]
        # Bewaar huidige filter
        currentFilter = layer.subsetString()
        try:
            # Verwijder tijdelijk de filter
            layer.setSubsetString("")
            # Controleer welke verdiepingen al bestaan voor dit object
            request = QC.QgsFeatureRequest().setFilterExpression(
                '"{}" = {} AND "verdieping" >= {} AND "verdieping" <= {}'.format(
                    foreignKey, objectId, verdieping, verdiepingMax))
            verdiepingen = sorted(set(feature['verdieping'] for feature in layer.getFeatures(request)))
            return verdiepingen
        finally:
            # Herstel oorspronkelijke filter
            layer.setSubsetString(currentFilter)

    def run_tekenen(self):
        """init teken widget"""
        self.baseWidget.done.setVisible(False)
        self.baseWidget.done_png.setVisible(False)
        if not self.baseWidget.parent.tekenWidget:
            self.baseWidget.parent.tekenWidget = oivTekenWidget(self)
        subString = "verdieping = " + str(self.comboBox.currentText())
        UG.set_layer_substring(subString)
        self.baseWidget.parent.tekenWidget.drawbuttonframe.setVisible(True)
        UG.set_symbol_size_visible(self.baseWidget, True)
        self.baseWidget.parent.tekenWidget.pand_id.setText(self.pand_id.text())
        self.baseWidget.parent.tekenWidget.bouwlaag.setText(str(self.comboBox.currentText()))
        self.show_subwidget(True, self.baseWidget.parent.tekenWidget)

    def openBagviewer(self):
        """open url based on BAG pand_id, i.v.m. terugmelden"""
        url = PC.PAND["bagviewerurl"] + str(self.pand_id.text())
        UC.open_url(url)

    def run_delete(self):
        layerName = PC.PAND["bouwlaaglayername"]
        ilayer = UC.getlayer_byname(layerName)
        objectId = self.pand_id.text()
        request = QC.QgsFeatureRequest().setFilterExpression('"pand_id" = ' + "'{}'".format(objectId))
        ifeature = UC.featureRequest(ilayer, request)
        if ifeature:
            ilayer.selectByIds([ifeature.id()])
            child_layers = self.select_child_objects(ifeature.id())
        reply = MSG.showMsgBox('deleteobject_question')
        if not reply:
            #als "nee" deselecteer alle geselecteerde features
            ilayer.deselect(ifeature.id())
            for layer in child_layers:
                layer.selectByIds([])            
        elif reply:
            #als "ja" -> verwijder de feature op basis van het unieke feature id
            ilayer.startEditing()
            ilayer.deleteFeature(ifeature.id())
            ilayer.commitChanges()
            UC.refresh_layers(self.iface)
            #set actieve bouwlaag to 1 and fill combobox
            self.bouwlagen_to_combobox(ifeature.id(), 0)

    def select_child_objects(self, objectId):
        """selecteer gerelateerde child-objecten"""
        layerNames = CH.get_childlayers(PC.PAND["configtable"])
        layers = []
        if PC.PAND["bouwlaaglayername"] in layerNames:
            layerNames.remove(PC.PAND["bouwlaaglayername"])
        for layerName in layerNames:
            layer = UC.getlayer_byname(layerName)
            if layer:
                request = QC.QgsFeatureRequest().setFilterExpression(f'"verdieping_id" = {objectId}')
                features = list(layer.getFeatures(request))
                layer.selectByIds([feature.id() for feature in features])
                layers.append(layer)
        return layers

    def run_move_rotate_tool(self):
        """activate the selecttool"""
        SH.safe_disconnect(self.selectTool.geomSelected)
        self.selectTool.expectedLayerName = PC.PAND["bouwlaaglayername"]
        self.canvas.setMapTool(self.selectTool)
        self.iface.messageBar().pushMessage("Info", "Selecteer een bouwlaag door erop te klikken", level=QC.Qgis.Info)
        self.selectTool.geomSelected.connect(self.run_move_rotate)

    def run_move_rotate(self, ilayer, ifeature):
        savedDelta = self.baseWidget.rotate_move_bouwlaag_values
        centroid = ifeature.geometry().centroid().asPoint()
        deltaX, deltaY, rotation, reply = MultiEditBouwlaagDialog.get_multi_edit_values(self, ifeature, ilayer, savedDelta)
        if reply:
            self.stop_move_rotate(ifeature.id(), centroid, deltaX, deltaY, rotation)
            ilayer.commitChanges()
        else:
            ilayer.rollBack()

    def stop_move_rotate(self, bouwlaagId, centroid, deltaX, deltaY, rotation):
        """na de actie verschuiven/bewerken moeten de betreffende lagen opgeslagen worden en bewerken moet worden opgeslagen"""
        layerNames = CH.get_childlayers(PC.PAND["configtable"])
        layerNames.remove(PC.PAND["bouwlaaglayername"])
        for layerName in layerNames:
            layer = UC.getlayer_byname(layerName)
            field_idx = layer.fields().indexOf("rotatie")
            layer.startEditing()
            request = QC.QgsFeatureRequest().setFilterExpression('"verdieping_id" = ' + "'{}'".format(bouwlaagId))
            it = layer.getFeatures(request)
            for feat in it:
                geom = feat.geometry()
                geom.rotate(rotation, centroid)
                geom.translate(deltaX , deltaY)
                layer.changeGeometry(feat.id(), geom)
                if field_idx != -1:
                    if feat["rotatie"]:
                        rotation_old = int(feat["rotatie"])
                    else:
                        rotation_old = 0
                    layer.changeAttributeValue(feat.id(), field_idx, rotation_old + rotation)                
            layer.commitChanges()
            layer.reload()
            
    def run_print(self):
        self.iface.messageBar().pushMessage("Info", "Teken de polgoon voor het print extent", level=QC.Qgis.Info)
        self.printCoverageLayer = PR.create_temp_print_layer("pand_id")
        self.bouwlaag_print.setEnabled(False)
        self.draw_print_polygon()

    def get_bouwlaag_id(self):
        layerName = PC.PAND["bouwlaaglayername"]
        layer = UC.getlayer_byname(layerName)
        objectId = self.pand_id.text()
        request = QC.QgsFeatureRequest().setFilterExpression('"pand_id" = ' + "'{}'".format(objectId))
        ifeature = UC.featureRequest(layer, request)
        return ifeature.id()
   
    def get_intersecting_objects(self, geom):
        layerName = PC.OBJECT["terreinlayername"]
        layer = UC.getlayer_byname(layerName)
        intersectingObjects = []
        for feat in layer.getFeatures():
            if feat.geometry().intersection(geom):
                intersectingObjects.append(feat["formelenaam"])
        return intersectingObjects

    def resume_printing(self, geom):
        directory = ''
        arrBouwlagen = list(reversed([self.comboBox.itemText(i) for i in range(self.comboBox.count())]))
        arrObjects = self.get_intersecting_objects(geom)
        printWhat, reply, legenda, objectnaam = PrintDialog.get_print_bouwlagen(arrBouwlagen, arrObjects)
        QC.QgsExpressionContextUtils.setProjectVariable(QC.QgsProject.instance(), 'selected_bagpand', '')
        if reply:
            if printWhat[0] == 'current':
                arrBouwlagen = [self.comboBox.currentText()]
            elif printWhat[0] == 'selection':
                arrBouwlagen = printWhat[1]
            directory = PQtW.QFileDialog().getExistingDirectory()
        if directory != '' and reply:
            bouwlaagOrg = self.comboBox.currentText()
            columnId1 = self.printCoverageLayer.dataProvider().fieldNameIndex("pand_id")
            columnId2 = self.printCoverageLayer.dataProvider().fieldNameIndex("formelenaam")
            columnId3 = self.printCoverageLayer.dataProvider().fieldNameIndex("verdieping")
            for bouwlaag in arrBouwlagen:
                subString = "verdieping = {}".format(bouwlaag)
                UG.set_layer_substring(subString)
                self.printCoverageLayer.startEditing()
                bouwlaagId = self.get_bouwlaag_id()
                for feature in self.printCoverageLayer.getFeatures():
                    self.printCoverageLayer.changeAttributeValue(feature.id(), columnId1, bouwlaagId)
                    self.printCoverageLayer.changeAttributeValue(feature.id(), columnId2, objectnaam)
                    self.printCoverageLayer.changeAttributeValue(feature.id(), columnId3, bouwlaag)
                self.printCoverageLayer.commitChanges()
                fileName = '{}_verdieping_{}'.format(objectnaam, bouwlaag)
                rotation = self.canvas.rotation()
                reply, directory = PR.load_composer(directory, 'bouwlaag', fileName, 'polygon', rotation, legenda)
            MSG.showMsgBox(reply, directory)
            subString = "verdieping = {}".format(bouwlaagOrg)
            UG.set_layer_substring(subString)
        self.iface.actionPan().trigger()
        qinst = QC.QgsProject.instance()
        qinst.removeMapLayer(qinst.mapLayersByName("tempPrintCoverage")[0].id())
        self.bouwlaag_print.setEnabled(True)
        QC.QgsExpressionContextUtils.setProjectVariable(QC.QgsProject.instance(), 'selected_bagpand', str(self.pand_id.text()))
        self.iface.actionPan().trigger()

    def draw_print_polygon(self):
        drawTool = self.baseWidget.drawTool
        drawTool.captureMode = 2
        drawTool.layer = self.printCoverageLayer
        drawTool.canvas = self.canvas
        drawTool.onGeometryAdded = self.place_feature
        self.canvas.setMapTool(drawTool)
        drawTool.baseWidget = self.baseWidget

    def place_feature(self, points, snapAngle):
        """Save and place feature on the canvas"""
        tempFeature = QC.QgsFeature()
        tempFields = self.printCoverageLayer.fields()
        tempFeature.initAttributes(tempFields.count())
        tempFeature.setFields(tempFields)
        self.iface.setActiveLayer(self.printCoverageLayer)
        geom = QC.QgsGeometry.fromPolygonXY([points])
        tempFeature.setGeometry(geom)
        UC.write_layer(self.printCoverageLayer, tempFeature)
        RH.set_printcoverage_style(self.iface, self.printCoverageLayer)
        self.resume_printing(geom)

    def check_werkvoorraad(self):
        layerName = 'Werkvoorraad verdiepingen'
        ilayer = UC.getlayer_byname(layerName)
        request = QC.QgsFeatureRequest().setFilterExpression('"pand_id" = ' + "'{}'".format(self.pandId))
        it = ilayer.getFeatures(request)
        if len(list(it)) > 0:
            self.bouwlaag_inventory.setEnabled(True)
        else:
            self.bouwlaag_inventory.setEnabled(False)

    def run_werkvoorraad(self):
        werkvoorraadWidget = OWW.oivWerkvoorraadWidget(self)
        werkvoorraadWidget.bouwlaagOfObject = 'Bouwlaag'
        werkvoorraadWidget.initUI()
        self.show_subwidget(True, werkvoorraadWidget)
        
    def run_import(self):
        """initiate import widget"""
        importwidget = oivImportFileWidget(self)
        self.show_subwidget(True, importwidget)

class BouwlaagDialog(PQtW.QDialog):
    def __init__(self, parent=None):
        super(BouwlaagDialog, self).__init__(parent)
        verdiepingen = PC.PAND["verdiepingen"]
        minVerdieping = verdiepingen["min"]
        maxVerdieping = verdiepingen["max"]
        self.setWindowTitle("Verdieping toevoegen")
        qlayout = PQtW.QVBoxLayout(self)
        self.qlineA = PQtW.QLabel(self)
        self.qlineB = PQtW.QLabel(self)
        self.qlineC = PQtW.QLabel(self)
        self.qComboA = PQtW.QComboBox(self)
        self.qComboB = PQtW.QComboBox(self)
        self.qlineA.setText('U kunt meerdere verdiepingen in 1x creëren, door "Van:" en "Tot en met:" in te vullen.\n')
        self.qlineB.setText("Van:")
        self.qlineC.setText("Tot en met:")
        for i in range(maxVerdieping - minVerdieping + 1):
            self.qComboA.addItem(str(maxVerdieping - i))
            self.qComboB.addItem(str(maxVerdieping - i))
            if maxVerdieping - i == 0:
                init_index = i
        self.qComboA.setCurrentIndex(init_index)
        self.qComboB.setCurrentIndex(init_index)
        self.qComboA.setFixedWidth(100)
        self.qComboA.setMaxVisibleItems(30)
        self.qComboB.setFixedWidth(100)
        self.qComboB.setMaxVisibleItems(30)
        self.qComboA.currentIndexChanged.connect(self.set_comboboxB)
        qlayout.addWidget(self.qlineA)
        qlayout.addWidget(self.qlineB)
        qlayout.addWidget(self.qComboA)
        qlayout.addWidget(self.qlineC)
        qlayout.addWidget(self.qComboB)
        buttons = PQtW.QDialogButtonBox(
            PQtW.QDialogButtonBox.Ok | PQtW.QDialogButtonBox.Cancel,
            PQtC.Qt.Horizontal, self)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        qlayout.addWidget(buttons)

    def set_comboboxB(self):
        ind = self.qComboA.currentIndex()
        self.qComboB.setCurrentIndex(ind)

    @staticmethod
    def getBouwlagen(parent=None):
        dialog = BouwlaagDialog(parent)
        result = dialog.exec_()
        return (int(dialog.qComboA.currentText()), int(dialog.qComboB.currentText()), result == PQtW.QDialog.Accepted)

class MultiEditBouwlaagDialog(PQtW.QDialog):
    def __init__(self, parent=None, ifeature=None, ilayer=None, savedDelta=None):
        super(MultiEditBouwlaagDialog, self).__init__(parent)
        self.setWindowTitle("Verdieping roteren en verplaatsen")
        self.savedDelta = savedDelta
        qlayout = PQtW.QGridLayout(self)
        self.ilayer = ilayer
        self.ifeature = ifeature
        self.qlineMove = PQtW.QLabel(self)
        self.qlineX = PQtW.QLabel(self)
        self.qlineY = PQtW.QLabel(self)
        self.qlineXtot = PQtW.QLabel(self)
        self.qlineYtot = PQtW.QLabel(self)
        self.qlineRotate = PQtW.QLabel(self)
        self.qSpinBoxXmtr = PQtW.QSpinBox(self)
        self.qSpinBoxXmtr.setRange(-10000, 10000)
        self.qSpinBoxXmtr.setSuffix(" m")
        self.qSpinBoxXcm = PQtW.QSpinBox(self)
        self.qSpinBoxXcm.setRange(-10000, 10000)
        self.qSpinBoxXcm.setSuffix(" cm")
        self.qSpinBoxYmtr = PQtW.QSpinBox(self)
        self.qSpinBoxYmtr.setRange(-100, 100)
        self.qSpinBoxYmtr.setSuffix(" m")
        self.qSpinBoxYcm = PQtW.QSpinBox(self)
        self.qSpinBoxYcm.setRange(-100, 100)
        self.qSpinBoxYcm.setSuffix(" cm")
        self.qSpinBoxRotate = PQtW.QSpinBox(self)
        self.qSpinBoxRotate.setMinimum(-360)
        self.qSpinBoxRotate.setMaximum(360)
        self.qlineMove.setText("Verplaatsen")
        self.qlineRotate.setText("Draaien")
        self.qlineX.setText("X:")
        self.qlineY.setText("Y:")
        self.qlineXtot.setText("0,0 m")
        self.qlineYtot.setText("0,0 m")
        self.qbtnLoadValues = PQtW.QPushButton(self)
        self.qbtnLoadValues.setText("Laad vorige waarden")
        qlayout.addWidget(self.qbtnLoadValues, 0, 2, 1, 2)
        qlayout.addWidget(self.qlineMove, 0, 0)
        qlayout.addWidget(self.qlineX, 1, 0)
        qlayout.addWidget(self.qSpinBoxXmtr, 1, 1)
        qlayout.addWidget(self.qSpinBoxXcm, 1, 2)
        qlayout.addWidget(self.qlineXtot, 1, 3)
        qlayout.addWidget(self.qlineY, 2, 0)
        qlayout.addWidget(self.qSpinBoxYmtr, 2, 1)
        qlayout.addWidget(self.qSpinBoxYcm, 2, 2)
        qlayout.addWidget(self.qlineYtot, 2, 3)
        qlayout.addWidget(self.qlineRotate, 3, 0)
        qlayout.addWidget(self.qSpinBoxRotate, 3, 1)
        buttons = PQtW.QDialogButtonBox(
            PQtW.QDialogButtonBox.Ok | PQtW.QDialogButtonBox.Cancel,
            PQtC.Qt.Horizontal, self)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        self.qSpinBoxXmtr.valueChanged.connect(self.move_and_rotate)
        self.qSpinBoxYmtr.valueChanged.connect(self.move_and_rotate)
        self.qSpinBoxXcm.valueChanged.connect(self.move_and_rotate)
        self.qSpinBoxYcm.valueChanged.connect(self.move_and_rotate)
        self.qSpinBoxRotate.valueChanged.connect(self.move_and_rotate)
        qlayout.addWidget(buttons, 4, 0, 1, 4)
        if savedDelta:
            self.qbtnLoadValues.clicked.connect(self.set_saved_delta)

    def set_saved_delta(self):
        self.qSpinBoxXmtr.setValue(self.savedDelta["deltaXmtr"])
        self.qSpinBoxYmtr.setValue(self.savedDelta["deltaYmtr"])
        self.qSpinBoxXcm.setValue(self.savedDelta["deltaXcm"])
        self.qSpinBoxYcm.setValue(self.savedDelta["deltaYcm"])
        self.qSpinBoxRotate.setValue(self.savedDelta["deltaRotate"])

    def move_and_rotate(self):
        geom = self.ifeature.geometry()
        deltaX = round(self.qSpinBoxXmtr.value() + self.qSpinBoxXcm.value() / 100, 2)
        deltaY = round(self.qSpinBoxYmtr.value() + self.qSpinBoxYcm.value() / 100, 2)
        self.qlineXtot.setText(str(deltaX)  + " m")
        self.qlineYtot.setText(str(deltaY)  + " m")
        rotation = self.qSpinBoxRotate.value()
        geom.translate(deltaX, deltaY)
        geom.rotate(rotation, geom.centroid().asPoint())
        self.ilayer.startEditing()
        self.ilayer.changeGeometry(self.ifeature.id(), geom)
        self.ilayer.reload()

    @staticmethod
    def get_multi_edit_values(parent=None, ifeature=None, ilayer=None, savedDelta=None):
        dialog = MultiEditBouwlaagDialog(parent, ifeature, ilayer, savedDelta)
        result = dialog.exec_()
        parent.baseWidget.rotate_move_bouwlaag_values["deltaXmtr"] = dialog.qSpinBoxXmtr.value()
        parent.baseWidget.rotate_move_bouwlaag_values["deltaYmtr"] = dialog.qSpinBoxYmtr.value()
        parent.baseWidget.rotate_move_bouwlaag_values["deltaXcm"] = dialog.qSpinBoxXcm.value()
        parent.baseWidget.rotate_move_bouwlaag_values["deltaYcm"] = dialog.qSpinBoxYcm.value()
        parent.baseWidget.rotate_move_bouwlaag_values["deltaRotate"] = dialog.qSpinBoxRotate.value()
        deltaX = round(dialog.qSpinBoxXmtr.value() + dialog.qSpinBoxXcm.value() / 100, 2)
        deltaY = round(dialog.qSpinBoxYmtr.value() + dialog.qSpinBoxYcm.value() / 100, 2)
        return (deltaX, deltaY, dialog.qSpinBoxRotate.value(), result == PQtW.QDialog.Accepted)
    
class PrintDialog(PQtW.QDialog):
    def __init__(self, arrBouwlagen, arrObjects, parent=None):
        super(PrintDialog, self).__init__(parent)
        self.setWindowTitle("Verdiepingen printen")
        self.chkBoxDict = {}
        qlayout = PQtW.QVBoxLayout(self)
        self.qlineA = PQtW.QLabel(self)
        self.qRadioBtnCurrent = PQtW.QRadioButton(self)
        self.qRadioBtnAll = PQtW.QRadioButton(self)
        self.qRadioBtnSelection = PQtW.QRadioButton(self)
        self.qlineA.setText("Selecteer welke verdiepingen u wilt printen")
        self.qRadioBtnCurrent.setToolTip("Huidige verdieping")
        self.qRadioBtnCurrent.setText("Huidige verdieping")
        self.qRadioBtnAll.setToolTip("Alle verdiepingen")
        self.qRadioBtnAll.setText("Alle verdiepingen")
        self.qRadioBtnSelection.setToolTip("Verdiepingen selecteren")
        self.qRadioBtnSelection.setText("Verdiepingen selecteren")
        qlayout.addWidget(self.qlineA)
        qlayout.addWidget(self.qRadioBtnCurrent)
        qlayout.addWidget(self.qRadioBtnAll)
        qlayout.addWidget(self.qRadioBtnSelection)
        for bouwlaag in arrBouwlagen:
            chkBox = PQtW.QCheckBox(self)
            chkBox.setText(bouwlaag)
            chkBox.setVisible(False)
            qlayout.addWidget(chkBox)
            self.chkBoxDict[bouwlaag] = chkBox
            chkBox = None
        self.qlineB = PQtW.QLabel(self)
        self.qlineB.setText("Bij welk object hoort deze verdieping:")
        qlayout.addWidget(self.qlineB)
        self.cmbBoxObject = PQtW.QComboBox(self)
        self.cmbBoxObject.addItems(arrObjects)
        qlayout.addWidget(self.cmbBoxObject)     
        self.qlineC = PQtW.QLabel(self)
        self.qlineC.setText("Voeg een legenda toe:")
        qlayout.addWidget(self.qlineC)
        self.cmbBoxLegenda = PQtW.QComboBox(self)
        self.cmbBoxLegenda.addItems([''] + PC.OBJECT["objecttypes"])
        qlayout.addWidget(self.cmbBoxLegenda)
        buttons = PQtW.QDialogButtonBox(
            PQtW.QDialogButtonBox.Ok | PQtW.QDialogButtonBox.Cancel,
            PQtC.Qt.Horizontal, self)
        buttons.accepted.connect(self.get_checked_radiobutton)
        buttons.rejected.connect(self.reject)
        spacerItem = PQtW.QSpacerItem(0, 0, PQtW.QSizePolicy.Policy.Minimum, PQtW.QSizePolicy.Policy.Expanding)
        qlayout.addItem(spacerItem)
        qlayout.addWidget(buttons)
        self.qRadioBtnCurrent.setChecked(True)
        self.qRadioBtnSelection.clicked.connect(lambda: self.set_selection_visible(self.chkBoxDict, True))
        self.qRadioBtnAll.clicked.connect(lambda: self.set_selection_visible(self.chkBoxDict, False))
        self.qRadioBtnCurrent.clicked.connect(lambda: self.set_selection_visible(self.chkBoxDict, False))

    def set_selection_visible(self, chkBoxDict, visible):
        for key, value in chkBoxDict.items():
            value.setVisible(visible)

    def get_checked_radiobutton(self, accepted=False):
        reply = None
        if self.qRadioBtnCurrent.isChecked():
            reply = ['current']
        if self.qRadioBtnAll.isChecked():
            reply = ['all']
        if self.qRadioBtnSelection.isChecked():
            bouwlagenArr = []
            for key, value in self.chkBoxDict.items():
                if value.isChecked():
                    bouwlagenArr.append(key)
            reply = ['selection', bouwlagenArr]
        if reply and accepted:
            return reply
        else:
            self.accept()

    @staticmethod
    def get_print_bouwlagen(arrBouwlagen, arrObjects, parent=None):
        dialog = PrintDialog(arrBouwlagen, arrObjects, parent)
        result = dialog.exec_()
        return (dialog.get_checked_radiobutton(True), result == PQtW.QDialog.Accepted
                , dialog.cmbBoxLegenda.currentText(), dialog.cmbBoxObject.currentText())
