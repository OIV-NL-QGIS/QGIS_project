"""drawing class for repressief object"""
import os

from qgis.PyQt import uic
import qgis.PyQt.QtWidgets as PQtW
from qgis.PyQt.QtGui import QIcon
import qgis.PyQt.QtCore as PQtC
import qgis.core as QC

from ..tools import stackwidget as SW
from ..tools import editFeature as EF
from ..tools.multi_edit_dialog import MultiEditDialog
from ..tools.tekenwidget_base import TekenWidgetMixin
from ..helpers import utils_core as UC
from ..helpers import utils_gui as UG
from ..helpers import drawing_helper as DW
from ..helpers import configdb_helper as CH
from ..helpers import constants as PC
from ..helpers import messages as MSG


FORM_CLASS, _ = uic.loadUiType(os.path.join(
    os.path.dirname(__file__), PC.OBJECT["tekenwidgetui"]))


class oivObjectTekenWidget(TekenWidgetMixin, PQtW.QDockWidget, FORM_CLASS):

    configTable = PC.OBJECT["configtable"]
    actionDict = PC.ACTIONDICTOBJECT
    tabWidgetName = 'tabWidgetObject'
    selectToolLayerName = PC.OBJECT["objectlayername"]
    canSnap = True

    repressiefobjectwidget = None
    parent = None
    drawLayer = None
    identifier = None
    parentLayerName = None
    drawLayerType = None
    editableLayerNames = []
    moveLayerNames = []
    snapSymbols = []
    tabWidget = None
    anchorPoints = None

    def __init__(self, parent=None):
        super(oivObjectTekenWidget, self).__init__(parent)
        self.setupUi(self)
        self.parent = parent
        self.baseWidget = parent.baseWidget
        self.selectTool = parent.selectTool
        self.polygonSelectTool = parent.polygonSelectTool
        self.iface = parent.iface
        self.canvas = parent.canvas
        self.initUI()

    def initUI(self):
        """intitiate the UI elemets on the widget"""
        UG.set_lengte_oppervlakte_visibility(self.baseWidget, False, False, False, False)
        self.object_id.setVisible(False)
        self.drawbuttonframe.setVisible(True)
        self.move.clicked.connect(self.run_move_point)
        self.identify.clicked.connect(self.run_edit_tool)
        self.select.clicked.connect(self.run_select_tool)
        self.delete_f.clicked.connect(self.run_delete_tool)
        self.pan.clicked.connect(self.activatePan)
        self.baseWidget.done.setVisible(False)
        self.baseWidget.done_png.setVisible(False)
        self.baseWidget.filter_objecten.setVisible(False)
        self.baseWidget.label_filter.setVisible(False)
        self.baseWidget.info_of_interest.setVisible(False)
        self.baseWidget.label_info_of_interest.setVisible(False)
        self.terug.clicked.connect(self.close_object_tekenen_show_base)
        self.init_draw_buttons()

    def close_object_tekenen_show_base(self):
        self.activatePan()
        try:
            self.selectTool.geomSelected.disconnect()
        except:
            pass
        self.close()
        self.parent.show_subwidget(False)
        self.drawbuttonframe.setVisible(False)
        self.baseWidget.done.setVisible(True)
        self.baseWidget.done_png.setVisible(True)
        self.baseWidget.filter_objecten.setVisible(True)
        self.baseWidget.label_filter.setVisible(True)
        self.baseWidget.info_of_interest.setVisible(True)
        self.baseWidget.label_info_of_interest.setVisible(True)
        self.baseWidget.cadframe.setVisible(False)
        self.baseWidget.defaultframe.setVisible(False)
        self.baseWidget.symbol_size.setCurrentIndex(1)
        self.baseWidget.tabWidget.setTabVisible(0, True)
        #self.terug.clicked.disconnect(self.close_object_tekenen_show_base)

    def run_select_tool(self):
        """activate the select feature tool"""
        self.polygonSelectTool.canvas = self.canvas
        self.polygonSelectTool.onGeometryAdded = self.select_features
        self.polygonSelectTool.parent = self
        self.canvas.setMapTool(self.polygonSelectTool)

    def get_snap_features(self):
        layerNamesTup = CH.get_childlayers_ob_point()
        snapLayerNames = [i[0] for i in layerNamesTup]
        objectId = self.object_id.text()
        possibleSnapFeatures = UC.get_possible_snapFeatures_object(snapLayerNames, objectId)
        return possibleSnapFeatures

    def get_multi_layer_names(self):
        """lagen die bij meervoudig verplaatsen/roteren meegaan"""
        return [i[0] for i in CH.get_chidlayers_ob()]

    def get_parent_layer_name(self, runLayer):
        """ouderlaag van de tekenlaag"""
        return CH.get_parentlayer_ob(runLayer)

    def get_object_id(self):
        """id van het object waarop getekend wordt"""
        return self.object_id.text()

    def get_draw_snap_features(self):
        """aan welke lagen kan worden gesnapt?"""
        return UC.get_possible_snapFeatures_object(DW.ROSNAPLAYERS, self.get_object_id())

    def get_anchor_symbol(self, defaultSize):
        """symboolnaam en grootte van een symbool met ankerpunt"""
        result = CH.get_type_layer_ob(self.drawLayer.name())
        typeLayerName = result[0]
        typeName = result[1]
        typeLayer = UC.getlayer_byname(typeLayerName)
        request = QC.QgsFeatureRequest().setFilterExpression('"{}" = '.format(typeName) + "'{}'".format(self.identifier))
        ifeature = UC.featureRequest(typeLayer, request)
        size = ifeature[defaultSize]
        symbolName = ifeature["symbol_name"] + '_' + ifeature["symbol_type"]
        return symbolName, size

    def after_feature_written(self):
        """het object is gewijzigd"""
        self.baseWidget.objectModified = True

    def select_features(self, points):
        geom = QC.QgsGeometry.fromPolygonXY([points])
        bbox = geom.boundingBox()
        req = QC.QgsFeatureRequest()
        filterRect = req.setFilterRect(bbox)
        layerNamesTup = CH.get_chidlayers_ob()
        layerNames = [i[0] for i in layerNamesTup]
        if PC.OBJECT["objectlayername"] in layerNames:
            layerNames.remove(PC.OBJECT["objectlayername"])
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
        reply = MSG.showMsgBox('deleteobject_question')
        if not reply:
            return
        for layerName in layerNames:
            layer = UC.getlayer_byname(layerName)
            EF.delete_features(layer, self.editableLayerNames, confirm=False)

    def select_feature(self, ilayer, ifeature):
        """catch emitted signal from selecttool"""
        self.iface.setActiveLayer(ilayer)
        ids = []
        ids.append(ifeature.id())
        ilayer.selectByIds(ids)
        ilayer.startEditing()
        self.selectTool.geomSelected.disconnect()
        self.run_select_tool()

    #open het formulier van een feature in een dockwidget, zodat de attributen kunnen worden bewerkt
    def edit_attribute(self, ilayer, ifeature):
        if ilayer.name() != PC.OBJECT["objectlayername"]:
            stackWidget = SW.oivStackWidget(self)
            self.activatePan()
            self.show_subwidget(True, stackWidget)
            stackWidget.parentWidget = self
            stackWidget.baseWidget = self.baseWidget
            stackWidget.isTekenen = True
            stackWidget.open_feature_form(ilayer, ifeature)
            self.baseWidget.objectModified = True
            stackWidget.show()
            self.selectTool.geomSelected.disconnect()

