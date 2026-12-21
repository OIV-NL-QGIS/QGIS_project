"""gedeelde functionaliteit voor de tekenwidgets (verdieping, object, info of interest)"""
import copy

import qgis.PyQt.QtCore as PQtC
import qgis.PyQt.QtWidgets as PQtW
from qgis.PyQt.QtGui import QIcon
import qgis.core as QC

from ..helpers import utils_core as UC
from ..helpers import utils_gui as UG
from ..helpers import constants as PC
from ..helpers import messages as MSG
from . import editFeature as EF
from . import stackwidget as SW
from .multi_edit_dialog import MultiEditDialog


class TekenWidgetMixin:
    """basisfunctionaliteit voor de tekenwidgets; subklassen zetten de drie attributen"""

    configTable = None      # naam van de config-tabel in configDB.db
    actionDict = None       # lege knoppenstructuur uit constants.py
    tabWidgetName = None    # objectnaam van de QTabWidget in het .ui-bestand
    selectToolLayerName = None  # laag die de select- en verplaatstool gebruiken voor coördinaten
    canSnap = False         # mag de punttool snappen bij symbolen die in de config op snap staan

    # gedeelde toestand van een tekenwidget
    identifier = None
    drawLayer = None
    drawLayerType = None
    parentLayerName = None
    editableLayerNames = []
    moveLayerNames = []
    snapSymbols = []
    tabWidget = None
    anchorPoints = None

    def init_common_ui(self):
        """knoppen koppelen, basiswidget aanpassen en tekenknoppen opbouwen"""
        UG.set_lengte_oppervlakte_visibility(self.baseWidget, False, False, False, False)
        self.move.clicked.connect(self.run_move_point)
        self.identify.clicked.connect(self.run_edit_tool)
        self.select.clicked.connect(self.run_select_tool)
        self.delete_f.clicked.connect(self.run_delete_tool)
        self.pan.clicked.connect(self.activatePan)
        self.terug.clicked.connect(self.close_tekenen)
        self.baseWidget.done.setVisible(False)
        self.baseWidget.done_png.setVisible(False)
        self.baseWidget.filter_objecten.setVisible(False)
        self.baseWidget.label_filter.setVisible(False)
        self.baseWidget.info_of_interest.setVisible(False)
        self.baseWidget.label_info_of_interest.setVisible(False)
        self.init_draw_buttons()

    def after_close(self):
        """haakje: widget-specifieke afronding na sluiten"""

    def close_tekenen(self):
        """sluit de tekenwidget en zet de basiswidget terug"""
        self.activatePan()
        try:
            self.selectTool.geomSelected.disconnect()
        except:  # pylint: disable=bare-except
            pass
        self.close()
        self.drawbuttonframe.setVisible(False)
        self.baseWidget.filter_objecten.setVisible(True)
        self.baseWidget.label_filter.setVisible(True)
        self.baseWidget.info_of_interest.setVisible(True)
        self.baseWidget.label_info_of_interest.setVisible(True)
        self.baseWidget.cadframe.setVisible(False)
        self.baseWidget.defaultframe.setVisible(False)
        self.baseWidget.symbol_size.setCurrentIndex(1)
        self.after_close()

    def init_draw_buttons(self):
        """lees de acties uit de config en bouw de tekenknoppen op"""
        actionList = copy.deepcopy(self.actionDict)
        actionList, self.editableLayerNames, self.moveLayerNames, self.snapSymbols, self.anchorPoints = \
            UG.get_actions(self.configTable, actionList)
        self.initActions(actionList)
        self.after_init_actions()

    def after_init_actions(self):
        """haakje voor subklassen; standaard niets"""

    def get_snap_features(self):
        """haakje voor subklassen: geometrieën waarop gesnapt kan worden"""
        return []

    def activatePan(self):
        """trigger pan function to loose other functions"""
        self.iface.actionPan().trigger()
        self.parent.moveTool.possibleSnapFeatures = []
        self.selectTool.possibleSnapFeatures = []

    def show_subwidget(self, show, widget=None):
        if show:
            self.baseWidget.tabWidget.setTabVisible(PC.TAB_SUB, False)
            self.baseWidget.tabWidget.addTab(widget, '')
            self.baseWidget.tabWidget.setCurrentIndex(PC.TAB_SUBSUB)
        else:
            self.baseWidget.tabWidget.setTabVisible(PC.TAB_SUB, True)
            self.baseWidget.tabWidget.setCurrentIndex(PC.TAB_SUB)
            self.baseWidget.tabWidget.removeTab(PC.TAB_SUBSUB)

    def _activate_select_tool(self, slot):
        """zet de gedeelde selecttool klaar voor deze widget en koppel slot"""
        try:
            self.selectTool.geomSelected.disconnect()
        except:  # pylint: disable=bare-except
            pass
        self.selectTool.possibleSnapFeatures = self.get_snap_features()
        self.selectTool.layer = UC.getlayer_byname(self.selectToolLayerName)
        self.selectTool.whichConfig = self.configTable
        self.selectTool.expectedLayerName = None
        self.canvas.setMapTool(self.selectTool)
        self.selectTool.geomSelected.connect(slot)

    def run_edit_tool(self):
        """activate the edit feature tool"""
        self._activate_select_tool(self.edit_attribute)

    def run_delete_tool(self):
        """activate delete feature tool"""
        self._activate_select_tool(self.delete)

    def delete(self, ilayer, ifeature):
        """Delete a feature"""
        ilayer.selectByIds([ifeature.id()])
        EF.delete_features(ilayer, self.editableLayerNames, confirm=True)
        self.run_delete_tool()

    def get_multi_layer_names(self):
        """haakje: lagen waarin bij meervoudig verplaatsen/roteren de geselecteerde features meegaan"""
        return []

    def run_move_point(self, multi=False):
        """om te verschuiven/roteren moeten de betreffende lagen op bewerken worden gezet"""
        for lyrName in self.moveLayerNames:
            moveLayer = UC.getlayer_byname(lyrName)
            moveLayer.startEditing()
        moveTool = self.parent.moveTool
        moveTool.possibleSnapFeatures = self.get_snap_features()
        moveTool.layer = UC.getlayer_byname(self.selectToolLayerName)
        moveTool.onMoved = self.stop_moveTool
        moveTool.multi = multi
        self.canvas.setMapTool(moveTool)

    def stop_moveTool(self, rotation, geom_old, geom_new, multi):
        """na verschuiven/roteren de lagen opslaan en bewerken uitzetten"""
        if multi:
            for layerName in self.get_multi_layer_names():
                layer = UC.getlayer_byname(layerName)
                layer.startEditing()
                if rotation:
                    field_idx = layer.fields().indexOf("rotatie")
                    for feat in layer.selectedFeatures():
                        if field_idx != -1:
                            layer.changeAttributeValue(feat.id(), field_idx, rotation)
                if geom_new:
                    for feat in layer.selectedFeatures():
                        geom = feat.geometry()
                        deltaX = geom_new.asPoint().x() - geom_old.asPoint().x()
                        deltaY = geom_new.asPoint().y() - geom_old.asPoint().y()
                        geom.translate(deltaX , deltaY)
                        layer.changeGeometry(feat.id(), geom)
                layer.commitChanges()
                layer.reload()
        else:
            for lyrName in self.moveLayerNames:
                moveLayer = UC.getlayer_byname(lyrName)
                moveLayer.commitChanges()
                moveLayer.reload()
            self.run_move_point()

    def get_parent_layer_name(self, runLayer):
        """haakje: naam van de ouderlaag van runLayer; standaard geen"""
        return None

    def get_object_id(self):
        """haakje: id van het pand/object waarop getekend wordt; standaard geen"""
        return None

    def get_draw_snap_features(self):
        """haakje: geometrieën waarop bij het tekenen gesnapt kan worden; standaard geen"""
        return []

    def get_anchor_symbol(self, defaultSize):
        """haakje: (symboolnaam, grootte) voor een symbool met ankerpunt; standaard geen verschuiving"""
        return None

    def on_object_changed(self):
        """haakje: na opslaan of bewerken van een feature; standaard niets"""

    def run_select_tool(self):
        """activate the select feature tool"""
        self.polygonSelectTool.canvas = self.canvas
        self.polygonSelectTool.onGeometryAdded = self.select_features
        self.polygonSelectTool.parent = self
        self.canvas.setMapTool(self.polygonSelectTool)

    def select_features(self, points):
        """selecteer de features binnen het getekende vlak en vraag wat ermee moet gebeuren"""
        geom = QC.QgsGeometry.fromPolygonXY([points])
        bbox = geom.boundingBox()
        req = QC.QgsFeatureRequest()
        filterRect = req.setFilterRect(bbox)
        layerNames = self.get_multi_layer_names()
        for layerName in layerNames:
            layer = UC.getlayer_byname(layerName)
            if UC.is_layer_visible(layer):
                feats = layer.getFeatures(filterRect)
                for feat in feats:
                    if feat.geometry().within(geom):
                        layer.select(feat.id())
        reply, ok = MultiEditDialog.get_multi_edit_action()
        if ok:
            if reply == 'delete':
                self.delete_multi(layerNames)
            if reply == 'move':
                self.run_move_point(True)
            if reply == 'rotate':
                self.run_move_point(True)
        else:
            for layerName in layerNames:
                layer = UC.getlayer_byname(layerName)
                layer.selectByIds([])

    def delete_multi(self, layerNames):
        """verwijder de geselecteerde features in de opgegeven lagen"""
        reply = MSG.showMsgBox('deleteobject_question')
        if not reply:
            return
        for layerName in layerNames:
            layer = UC.getlayer_byname(layerName)
            EF.delete_features(layer, self.editableLayerNames, confirm=False)

    def edit_attribute(self, ilayer, ifeature):
        """open het formulier van een feature in een dockwidget, zodat de attributen kunnen worden bewerkt"""
        if ilayer.name() != PC.OBJECT["objectlayername"]:
            stackWidget = SW.oivStackWidget(self)
            self.activatePan()
            self.show_subwidget(True, stackWidget)
            stackWidget.parentWidget = self
            stackWidget.baseWidget = self.baseWidget
            stackWidget.isTekenen = True
            stackWidget.open_feature_form(ilayer, ifeature)
            self.on_object_changed()
            stackWidget.show()

    def run_tekenen(self, _dummy, runLayer, feature_id):
        """activate the right draw action"""
        #welke pictogram is aangeklikt en wat is de bijbehorende tekenlaag
        self.identifier = feature_id
        self.drawLayer = UC.getlayer_byname(runLayer)
        self.drawLayerType = UC.check_layer_type(self.drawLayer)
        self.parentLayerName = self.get_parent_layer_name(runLayer)
        possibleSnapFeatures = self.get_draw_snap_features()
        if self.drawLayerType == "Point":
            pointTool = self.parent.pointTool
            pointTool.snapPt = None
            pointTool.snapping = False
            pointTool.startRotate = False
            pointTool.possibleSnapFeatures = possibleSnapFeatures
            if self.canSnap and self.identifier in self.snapSymbols:
                pointTool.snapping = True
            pointTool.layer = self.drawLayer
            self.canvas.setMapTool(pointTool)
            UG.set_lengte_oppervlakte_visibility(self.baseWidget, False, False, False, False)
            UG.set_symbol_size_visible(self.baseWidget, True)
            pointTool.onGeometryAdded = self.place_feature
        else:
            UG.set_symbol_size_visible(self.baseWidget, False)
            drawTool = self.parent.drawTool
            if self.drawLayerType == "LineString":
                drawTool.captureMode = 1
                UG.set_lengte_oppervlakte_visibility(self.baseWidget, True, True, False, True)
            else:
                drawTool.captureMode = 2
                UG.set_lengte_oppervlakte_visibility(self.baseWidget, True, True, True, True)
            drawTool.layer = self.drawLayer
            drawTool.possibleSnapFeatures = possibleSnapFeatures
            drawTool.canvas = self.canvas
            drawTool.onGeometryAdded = self.place_feature
            self.canvas.setMapTool(drawTool)
            drawTool.baseWidget = self.baseWidget

    def place_feature(self, points, snapAngle):
        """Save and place feature on the canvas"""
        defaultSize = None
        parentId = None
        anchorSymbol = None
        self.iface.setActiveLayer(self.drawLayer)
        if self.drawLayerType == 'Point':
            defaultSize = self.baseWidget.symbol_size.currentText()
            if self.identifier in self.anchorPoints["anchorpointtop"] or self.identifier in self.anchorPoints["anchorpointbottom"]:
                anchorSymbol = self.get_anchor_symbol(defaultSize)
        if points:
            parentId, childFeature = UC.construct_feature(self.drawLayerType, self.parentLayerName, points, self.get_object_id())
            if anchorSymbol:
                symbolName, size = anchorSymbol
                svg_bounds = UC.get_svg_bounds(symbolName, size)
                if self.identifier in self.anchorPoints["anchorpointtop"]:
                    delta = -svg_bounds["top"]
                elif self.identifier in self.anchorPoints["anchorpointbottom"]:
                    delta = svg_bounds["bottom"]
                childFeature = UC.move_point(childFeature, delta, snapAngle)
        if parentId is not None:
            buttonCheck = UC.get_attributes(parentId, childFeature, snapAngle, self.identifier, self.drawLayer, self.configTable, defaultSize)
            if buttonCheck != 'Cancel':
                UC.write_layer(self.drawLayer, childFeature)
                self.on_object_changed()
        self.run_tekenen('dummy', self.drawLayer.name(), self.identifier)

    def initActions(self, actionList):
        """connect all the buttons to the action"""
        cnti = 0
        cntj = 0
        sizePolicy = PQtW.QSizePolicy(PQtW.QSizePolicy.Policy.Minimum, PQtW.QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        self.tabWidget = self.findChild(PQtW.QTabWidget, self.tabWidgetName)
        for tabblad, categorieen in actionList.items():
            widget = PQtW.QWidget()
            self.tabWidget.addTab(widget, tabblad)
            qlayout = PQtW.QGridLayout()
            for categorie, actions in categorieen.items():
                if actions:
                    label = PQtW.QLabel()
                    qlayout.addWidget(label, cnti, cntj, 1, 5)
                    label.setText(categorie)
                cnti += 1
                cntj = 0
                for action in actions:
                    runLayerName = action[0]
                    buttonNr = action[1]
                    buttonName = str(action[2].lower())
                    buttonIcon = action[3]
                    landOfReg = action[4]
                    strButton = PQtW.QPushButton()
                    if landOfReg == 'landelijk':
                        strButton.setIcon(QIcon(":/plugins/oiv/config_files/svg/" + buttonIcon + ".svg"))
                    else:
                        strButton.setIcon(QIcon(":/plugins/oiv/config_files/png/" + buttonIcon + ".png"))
                    strButton.setToolTip(buttonName)
                    sizePolicy.setHeightForWidth(strButton.sizePolicy().hasHeightForWidth())
                    strButton.setSizePolicy(sizePolicy)
                    strButton.setIconSize(PQtC.QSize(28, 28))
                    qlayout.addWidget(strButton, cnti, cntj)
                    if strButton:
                        #set tooltip per buttonn
                        strButton.setToolTip(buttonName)
                        strButton.setStyleSheet("background-color: #e0e0e0")
                        #geef met de signal ook mee welke knop er is geklikt -> nr
                        strButton.clicked.connect(lambda dummy='dummyvar', rlayer=runLayerName, who=buttonNr: self.run_tekenen(dummy, rlayer, who))
                    if cntj == 4:
                        cntj = 0
                        cnti += 1
                    else:
                        cntj += 1
                cnti += 1
                cntj = 0
            spacerItem = PQtW.QSpacerItem(0, 0, PQtW.QSizePolicy.Policy.Minimum, PQtW.QSizePolicy.Policy.Expanding)
            qlayout.addItem(spacerItem, cnti, cntj+1)
            widget.setLayout(qlayout)
