"""drawing class for repressief object"""
import os

from qgis.PyQt import uic
import qgis.PyQt.QtWidgets as PQtW
import qgis.core as QC

from ..tools.tekenwidget_base import TekenWidgetMixin
from ..helpers import utils_core as UC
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

    parent = None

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
        self.object_id.setVisible(False)
        self.drawbuttonframe.setVisible(True)
        self.init_common_ui()

    def after_close(self):
        """basiswidget terugzetten naar het objectscherm"""
        self.parent.show_subwidget(False)
        self.baseWidget.done.setVisible(True)
        self.baseWidget.done_png.setVisible(True)
        self.baseWidget.tabWidget.setTabVisible(PC.TAB_TERREIN, True)

    def get_snap_features(self):
        snapLayerNames = CH.get_childlayers(self.configTable, layertypes=('point', 'label'))
        objectId = self.object_id.text()
        possibleSnapFeatures = UC.get_possible_snapFeatures_object(snapLayerNames, objectId)
        return possibleSnapFeatures

    def get_multi_layer_names(self):
        """lagen die bij meervoudig verplaatsen/roteren meegaan"""
        return CH.get_childlayers(self.configTable, foreign_key='object_id')

    def get_parent_layer_name(self, runLayer):
        """ouderlaag van de tekenlaag"""
        return CH.get_layer_config(self.configTable, runLayer)["parent_layer"]

    def get_object_id(self):
        """id van het object waarop getekend wordt"""
        return self.object_id.text()

    def get_draw_snap_features(self):
        """aan welke lagen kan worden gesnapt?"""
        return UC.get_possible_snapFeatures_object(DW.ROSNAPLAYERS, self.get_object_id())

    def get_anchor_symbol(self, defaultSize):
        """symboolnaam en grootte van een symbool met ankerpunt"""
        config = CH.get_layer_config(self.configTable, self.drawLayer.name())
        typeLayerName = config["type_layer_name"]
        typeName = config["type_layer_name_identifier"]
        typeLayer = UC.getlayer_byname(typeLayerName)
        request = QC.QgsFeatureRequest().setFilterExpression('"{}" = '.format(typeName) + "'{}'".format(self.identifier))
        ifeature = UC.featureRequest(typeLayer, request)
        size = ifeature[defaultSize]
        symbolName = ifeature["symbol_name"] + '_' + ifeature["symbol_type"]
        return symbolName, size

    def on_object_changed(self):
        """het object is gewijzigd"""
        self.baseWidget.objectModified = True

