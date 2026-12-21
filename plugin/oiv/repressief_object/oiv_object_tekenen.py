"""drawing class for repressief object"""
import os

from qgis.PyQt import uic
import qgis.PyQt.QtWidgets as PQtW
from qgis.PyQt.QtGui import QIcon
import qgis.PyQt.QtCore as PQtC
import qgis.core as QC

from ..tools import editFeature as EF
from ..tools.tekenwidget_base import TekenWidgetMixin
from ..helpers import utils_core as UC
from ..helpers import utils_gui as UG
from ..helpers import drawing_helper as DW
from ..helpers import configdb_helper as CH
from ..helpers import constants as PC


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

    def on_object_changed(self):
        """het object is gewijzigd"""
        self.baseWidget.objectModified = True

