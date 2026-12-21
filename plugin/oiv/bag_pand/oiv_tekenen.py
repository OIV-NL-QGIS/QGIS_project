"""draw items on pand"""
import os

from qgis.PyQt import uic
import qgis.PyQt.QtCore as PQtC
import qgis.PyQt.QtWidgets as PQtW
from qgis.PyQt.QtGui import QIcon
import qgis.core as QC

from ..tools import editFeature as EF
from ..tools.tekenwidget_base import TekenWidgetMixin
from ..helpers import utils_core as UC
from ..helpers import utils_gui as UG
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

    identifier = None
    parentLayerName = None
    drawLayerType = None
    drawLayer = None
    editableLayerNames = []
    moveLayerNames = []
    snapSymbols = []
    tabWidget = None
    anchorPoints = None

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
        UG.set_lengte_oppervlakte_visibility(self.baseWidget, False, False, False, False)
        self.pand_id.setVisible(False)
        self.drawbuttonframe.setVisible(True)
        self.move.clicked.connect(self.run_move_point)
        #connect buttons to the action
        self.identify.clicked.connect(self.run_edit_tool)
        self.select.clicked.connect(self.run_select_tool)
        self.delete_f.clicked.connect(self.run_delete_tool)
        self.terug.clicked.connect(self.close_bouwlaag_tekenen_show_base)
        self.pan.clicked.connect(self.activatePan)
        self.baseWidget.done.setVisible(False)
        self.baseWidget.done_png.setVisible(False)
        self.baseWidget.filter_objecten.setVisible(False)
        self.baseWidget.label_filter.setVisible(False)
        self.baseWidget.info_of_interest.setVisible(False)
        self.baseWidget.label_info_of_interest.setVisible(False)
        self.init_draw_buttons()

    def get_snap_features(self):
        layerNamesTup = CH.get_childlayers_bl_point()
        snapLayerNames = [i[0] for i in layerNamesTup]
        objectId = self.pand_id.text()
        possibleSnapFeatures = UC.get_possible_snapFeatures_bouwlaag(snapLayerNames, objectId)
        return possibleSnapFeatures

    def get_multi_layer_names(self):
        """lagen die bij meervoudig verplaatsen/roteren meegaan"""
        layerNames = [i[0] for i in CH.get_chidlayers_bl()]
        layerNames.remove(PC.PAND["bouwlaaglayername"])
        return layerNames

    def get_parent_layer_name(self, runLayer):
        """ouderlaag van de tekenlaag"""
        return CH.get_parentlayer_bl(runLayer)

    def get_object_id(self):
        """id van het pand waarop getekend wordt"""
        return self.pand_id.text()

    def get_draw_snap_features(self):
        """aan welke lagen kan worden gesnapt?"""
        baglayerName = PC.PAND["bagpandlayername"] + QC.QgsExpressionContextUtils.globalScope().variable('OIV_bag_connection')
        snapLayerNames = DW.BLSNAPLAYERS + [baglayerName]
        return UC.get_possible_snapFeatures_bouwlaag(snapLayerNames, self.get_object_id())

    def get_anchor_symbol(self, defaultSize):
        """symboolnaam en grootte van een symbool met ankerpunt"""
        result = CH.get_type_layer_bl(self.drawLayer.name())
        typeLayerName = result[0]
        typeName = result[1]
        typeLayer = UC.getlayer_byname(typeLayerName)
        request = QC.QgsFeatureRequest().setFilterExpression('"{}" = '.format(typeName) + "'{}'".format(self.identifier))
        ifeature = UC.featureRequest(typeLayer, request)
        size = ifeature["size_verdieping_" + defaultSize]
        symbolName = ifeature["symbol_name"] + '_' + ifeature["symbol_type"]
        return symbolName, size

    def close_bouwlaag_tekenen_show_base(self):
        """destroy and close self"""
        self.activatePan()
        try:
            self.selectTool.geomSelected.disconnect()
        except:
            None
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
        self.baseWidget.tabWidget.setTabVisible(1, True)
        #self.terug.clicked.connect(self.close_bouwlaag_tekenen_show_base)
