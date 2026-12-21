"""drawing class for repressief object"""
import os

from qgis.PyQt import uic
import qgis.core as QC
import qgis.PyQt.QtWidgets as PQtW

from ..helpers import utils_core as UC
from ..tools.tekenwidget_base import TekenWidgetMixin
from ..helpers import configdb_helper as CH
from ..helpers import constants as PC

FORM_CLASS, _ = uic.loadUiType(os.path.join(
    os.path.dirname(__file__), PC.INFO_INTEREST["tekenwidgetui"]))


class oivInfoOfInterestTekenWidget(TekenWidgetMixin, PQtW.QDockWidget, FORM_CLASS):

    configTable = PC.INFO_INTEREST["configtable"]
    actionDict = PC.ACTIONDICTIOI
    tabWidgetName = 'tabWidgetInfoOfInterest'
    selectToolLayerName = PC.PAND["bouwlaaglayername"]

    parent = None

    def __init__(self, parent=None):
        super(oivInfoOfInterestTekenWidget, self).__init__(parent)
        self.setupUi(self)
        self.parent = parent
        self.baseWidget = parent
        self.selectTool = parent.selectTool
        self.polygonSelectTool = parent.polygonSelectTool
        self.iface = parent.iface
        self.canvas = parent.canvas
        self.initUI()

    def initUI(self):
        """intitiate the UI elemets on the widget"""
        self.baseWidget.setVisible(True)
        self.init_common_ui()

    def after_init_actions(self):
        """na het opbouwen van de knoppen de info-of-interest-lagen zichtbaar maken"""
        self.set_layers_visible(True)

    def set_layers_visible(self, visible):
        for layerName in PC.INFO_INTEREST["layernames"]:
            layer = UC.getlayer_byname(layerName)
            layer_tree_root = QC.QgsProject.instance().layerTreeRoot()
            layer_tree_layer = layer_tree_root.findLayer(layer)
            layer_tree_layer.setItemVisibilityChecked(visible)
        layergroup = PC.INFO_INTEREST["layergroup"]
        QC.QgsProject.instance().layerTreeRoot().findGroup(layergroup).setItemVisibilityChecked(visible)

    def after_close(self):
        """basiswidget terugzetten en de info-of-interest-lagen verbergen"""
        self.baseWidget.tabWidget.setTabVisible(PC.TAB_TERREIN, True)
        self.baseWidget.tabWidget.setTabVisible(PC.TAB_VERDIEPING, True)
        self.baseWidget.tabWidget.setCurrentIndex(PC.TAB_TERREIN)
        self.baseWidget.tabWidget.removeTab(PC.TAB_SUB)
        self.set_layers_visible(False)
        self.baseWidget.tabWidget.setTabVisible(PC.TAB_INFO_OF_INTEREST, False)
        self.baseWidget.tabWidget.setTabVisible(PC.TAB_START, False)
        self.baseWidget.close_btn.setVisible(True)
        self.baseWidget.close_png.setVisible(True)
        self.baseWidget.handleDoneBtn(False)

    def get_snap_features(self):
        layerNamesTup = CH.get_childlayers_info_point()
        snapLayerNames = [i[0] for i in layerNamesTup]
        possibleSnapFeatures = UC.get_possible_snapFeatures_ioi(snapLayerNames)
        return possibleSnapFeatures

    def get_multi_layer_names(self):
        """lagen die bij selecteren, meervoudig verplaatsen/roteren en verwijderen meegaan"""
        return [i[0] for i in CH.get_childlayers_info()]

