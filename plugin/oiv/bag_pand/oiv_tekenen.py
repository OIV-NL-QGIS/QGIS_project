"""draw items on pand"""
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
    os.path.dirname(__file__), PC.PAND["tekenwidgetui"]))

class oivTekenWidget(TekenWidgetMixin, PQtW.QDockWidget, FORM_CLASS):
    """Organize all draw features on the map"""

    configTable = PC.PAND["configtable"]
    actionDict = PC.ACTIONDICTBOUWLAAG
    tabWidgetName = 'tabWidgetBouwlaag'
    selectToolLayerName = PC.PAND["bouwlaaglayername"]
    canSnap = True

    def __init__(self, parent=None):
        """Constructor."""
        super(oivTekenWidget, self).__init__(parent)
        self.setupUi(self)
        self.parent = parent
        self.baseWidget = parent.baseWidget
        self.iface = parent.iface
        self.canvas = parent.canvas
        self.selectTool = parent.selectTool 
        self.polygonSelectTool = parent.polygonSelectTool
        self.initUI()

    def initUI(self):
        """intitiate the UI elemets on the widget"""
        self.pand_id.setVisible(False)
        self.drawbuttonframe.setVisible(True)
        self.init_common_ui()

    def get_snap_features(self):
        snapLayerNames = CH.get_childlayers(self.configTable, layertypes=('point', 'label'))
        objectId = self.pand_id.text()
        possibleSnapFeatures = UC.get_possible_snapFeatures_bouwlaag(snapLayerNames, objectId)
        return possibleSnapFeatures

    def get_multi_layer_names(self):
        """lagen die bij meervoudig verplaatsen/roteren meegaan"""
        layerNames = CH.get_childlayers(self.configTable)
        layerNames.remove(PC.PAND["bouwlaaglayername"])
        return layerNames

    def get_parent_layer_name(self, runLayer):
        """ouderlaag van de tekenlaag"""
        return CH.get_layer_config(self.configTable, runLayer)["parent_layer"]

    def get_object_id(self):
        """id van het pand waarop getekend wordt"""
        return self.pand_id.text()

    def get_draw_snap_features(self):
        """aan welke lagen kan worden gesnapt?"""
        baglayerName = PC.bagpand_layername()
        snapLayerNames = DW.BLSNAPLAYERS + ([baglayerName] if baglayerName else [])
        return UC.get_possible_snapFeatures_bouwlaag(snapLayerNames, self.get_object_id())

    def get_anchor_symbol(self, defaultSize):
        """symboolnaam en grootte van een symbool met ankerpunt"""
        config = CH.get_layer_config(self.configTable, self.drawLayer.name())
        typeLayerName = config["type_layer_name"]
        typeName = config["type_layer_name_identifier"]
        typeLayer = UC.getlayer_byname(typeLayerName)
        request = QC.QgsFeatureRequest().setFilterExpression('"{}" = '.format(typeName) + "'{}'".format(self.identifier))
        ifeature = UC.featureRequest(typeLayer, request)
        size = ifeature["size_verdieping_" + defaultSize]
        symbolName = ifeature["symbol_name"] + '_' + ifeature["symbol_type"]
        return symbolName, size

    def after_close(self):
        """basiswidget terugzetten naar het pandscherm"""
        self.parent.show_subwidget(False)
        self.baseWidget.done.setVisible(True)
        self.baseWidget.done_png.setVisible(True)
        self.baseWidget.tabWidget.setTabVisible(PC.TAB_VERDIEPING, True)
