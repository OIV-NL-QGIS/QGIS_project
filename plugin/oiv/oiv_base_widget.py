"""init the oiv base widget"""
import os

from qgis.PyQt import uic
import qgis.PyQt.QtCore as PQtC
import qgis.PyQt.QtWidgets as PQtW
import qgis.core as QC

from .tools import filter_object as FO
from .helpers import qt_helper as QT
from .helpers import messages as MSG
from .helpers.constants import PLUGIN, PAND, OBJECT, HELPURL, bagpand_layername, STATUSRGL
from .helpers import utils_core as UC
from .bag_pand import oiv_pandgegevens as OPG
from .repressief_object import oiv_repressief_object as ORO
from .repressief_object import oiv_objectnieuw as OON
from .info_of_interest.oiv_info_of_interest import oivInfoOfInterestTekenWidget
from .helpers import constants as PC
from .helpers import utils_gui as UG

FORM_CLASS, _ = uic.loadUiType(os.path.join(
    os.path.dirname(__file__), PLUGIN["basewidget"]))


class oivBaseWidget(PQtW.QDockWidget, FORM_CLASS):
    """create dockwidget as base of the oiv plugin"""

    repressiefObjectWidget = None
    pandwidget = None
    objectModified = False
    rotate_move_bouwlaag_values = {
        "deltaXmtr" : 0,
        "deltaYmtr" : 0,
        "deltaXcm" : 0,
        "deltaYcm" : 0,
        "deltaRotate" : 0,
    }

    def __init__(self, parent=None):
        """Constructor."""
        super(oivBaseWidget, self).__init__(parent)
        self.setupUi(self)
        self.parent = parent
        self.iface = parent.iface
        self.canvas = parent.canvas
        self.pinTool = parent.pinTool
        self.pointTool = parent.pointTool
        self.selectTool = parent.selectTool
        self.polygonSelectTool = parent.polygonSelectTool
        self.identifyTool = parent.identifyTool
        self.drawTool = parent.drawTool
        self.moveTool = parent.moveTool
        self.initUI()

    def initUI(self):
        self.tabWidget.tabBarClicked.connect(self.handle_tabbar_clicked)
        self.tabWidget.setTabVisible(PC.TAB_START, False)
        self.tabWidget.setTabVisible(PC.TAB_INFO_OF_INTEREST, False)
        self.tabWidget.setCurrentIndex(PC.TAB_START)
        self.filter_objecten.clicked.connect(lambda: FO.init_filter_section(self))
        self.filterBtn.clicked.connect(lambda: FO.set_object_filter(self))
        self.info_of_interest.clicked.connect(self.run_info_of_interest)
        self.close_btn.clicked.connect(self.close_basewidget)
        self.done.setVisible(False)
        self.done_png.setVisible(False)
        self.filterframe.setVisible(False)
        self.defaultframe.setVisible(False)
        self.symbol_size.addItems(PC.SYMBOLSIZE)
        self.symbol_size.setCurrentIndex(1)
        self.cadframe.setVisible(False)
        titleBar = QT.getTitleBar()
        self.setTitleBarWidget(titleBar)
        self.statusregel.setText(STATUSRGL["start"])

    def handleDoneBtn(self, Status):
        self.done.setVisible(Status)
        self.done_png.setVisible(Status)
        self.close_btn.setVisible(not Status)
        self.close_png.setVisible(not Status)
        if Status:
            self.info_of_interest.setEnabled(False)
            self.filter_objecten.setEnabled(False)
            self.label_info_of_interest.setEnabled(False)
            self.label_filter.setEnabled(False)
        if not Status:
            self.tabWidget.setTabVisible(PC.TAB_START, False)
            self.tabWidget.setTabVisible(PC.TAB_TERREIN, True)
            self.tabWidget.setTabVisible(PC.TAB_VERDIEPING, True)
            self.tabWidget.setCurrentIndex(PC.TAB_START)
            self.bouwlaagFrame.setVisible(False)
            UG.set_layer_substring("verdieping = 0")
            self.objectFrame.setVisible(False)
            self.info_of_interest.setEnabled(True)
            self.filter_objecten.setEnabled(True)
            self.label_info_of_interest.setEnabled(True)
            self.label_filter.setEnabled(True)
            self.statusregel.setText(STATUSRGL["start"])
            QC.QgsExpressionContextUtils.setProjectVariable(QC.QgsProject.instance(), 'selected_bagpand', '')
            layerName = PC.PAND["bouwlaaglayername"]
            layer = UC.getlayer_byname(layerName)
            layer.reload()
        try:
            self.done.clicked.disconnect()
        except: # pylint: disable=bare-except
            pass

    def disconnectTabBouwlaag(self):
        try:
            self.bouwlaag_add.clicked.disconnect()
            self.bouwlaag_bag.clicked.disconnect()
            self.bouwlaag_delete.clicked.disconnect()
            self.bouwlaag_draw.clicked.disconnect()
            self.bouwlaag_info.clicked.disconnect()
            self.bouwlaag_inventory.clicked.disconnect()
            self.bouwlaag_print.clicked.disconnect()
        except: # pylint: disable=bare-except
            pass

    def disconnectTabObject(self):
        try:
            self.object_add.clicked.disconnect()
            self.object_bgt.clicked.disconnect()
            self.object_delete.clicked.disconnect()
            self.object_draw.clicked.disconnect()
            self.object_info.clicked.disconnect()
            self.object_inventory.clicked.disconnect()
            self.object_print.clicked.disconnect()
        except: # pylint: disable=bare-except
            pass

    def ask_history(self):
        if self.objectModified == True:
            reply = MSG.showMsgBox('modifyHistory')
            if not reply:
                self.repressiefObjectWidget.run_objectgegevens_bewerken()
            else:
                self.handleDoneBtn(False)
        else:
            self.handleDoneBtn(False)

    def handle_tabbar_clicked(self, index):
        if index == PC.TAB_TERREIN:
            self.tabWidget.setCurrentIndex(PC.TAB_TERREIN)
            self.run_identify_terrein()
            self.statusregelObject.setText(STATUSRGL["object"]["toggletab"])
            self.handleDoneBtn(True)
            self.done.clicked.connect(self.ask_history)
            self.tabWidget.setTabVisible(PC.TAB_VERDIEPING, False)
            self.disconnectTabBouwlaag()
        elif index == PC.TAB_VERDIEPING:
            self.tabWidget.setCurrentIndex(PC.TAB_VERDIEPING)
            self.run_identify_pand()
            self.statusregelBouwlaag.setText(STATUSRGL["verdieping"]["toggletab"])
            self.handleDoneBtn(True)
            self.done.clicked.connect(self.ask_history)
            self.tabWidget.setTabVisible(PC.TAB_TERREIN, False)
            self.disconnectTabObject()
        else:
            self.tabWidget.setTabVisible(PC.TAB_START, False)
            self.tabWidget.setCurrentIndex(PC.TAB_START)
            self.tabWidget.setTabVisible(PC.TAB_INFO_OF_INTEREST, False)
            self.tabWidget.setCurrentIndex(PC.TAB_INFO_OF_INTEREST)

    def run_identify_pand(self):
        """get the identification of a building from the user"""
        self.canvas.setMapTool(self.identifyTool)
        try:
            self.identifyTool.geomIdentified.disconnect()
        except: # pylint: disable=bare-except
            pass
        self.identifyTool.layer = UC.getlayer_byname(PC.PAND["bouwlaaglayername"])
        self.identifyTool.geomIdentified.connect(self.get_identified_pand)

    def run_identify_terrein(self):
        """get the identification of a building from the user"""
        self.canvas.setMapTool(self.identifyTool)
        try:
            self.identifyTool.geomIdentified.disconnect()
        except: # pylint: disable=bare-except
            pass
        self.identifyTool.geomIdentified.connect(self.get_identified_terrein)

    def get_identified_pand(self, ilayer, ifeature):
        """Return of identified layer and feature and get related object"""
        #the identified layer must be "Verdiepingen" or "BAG panden"
        if isinstance(ilayer, QC.QgsVectorLayer):
            if ilayer.name() == PAND["bouwlaaglayername"]:
                objectId = str(ifeature["pand_id"])
                self.run_bouwlagen(objectId, False)
            elif ilayer.name() == bagpand_layername():
                objectId = str(ifeature["identificatie"])
                self.run_bouwlagen(objectId, True)
        #if another layer is identified there is no object that can be determined, so a message is send to the user
        else:
            MSG.showMsgBox('noidentifiedobject')
        self.identifyTool.geomIdentified.disconnect()

    def get_identified_terrein(self, ilayer, ifeature):
        """Return of identified layer and feature and get related object"""
        #the identified layer must be "Object" or "Object terrein"
        drawLayer = UC.getlayer_byname(OBJECT["objectlayername"])
        if ilayer is None:
            self.run_new_object('wordt gekoppeld in de database', 'BGT', 'wordt gekoppeld in de database')
        elif ilayer.name() == bagpand_layername() and "PDOK" in ilayer.name():
            objectId = str(ifeature["identificatie"])
            bron = "BAG"
            bron_tabel = "Pand"
            self.run_new_object(objectId, bron, bron_tabel)
        elif ilayer.name() == bagpand_layername():
            objectId = str(ifeature["identificatie"])
            bron = ifeature["bron"]
            bron_tabel = ifeature["bron_tbl"]
            self.run_new_object(objectId, bron, bron_tabel)
        elif ilayer.name() == OBJECT["objectlayername"]:
            objectId = ifeature["id"]
            formeleNaam = ifeature["formelenaam"]
            self.run_object(formeleNaam, objectId)
        elif ilayer.name() == OBJECT["terreinlayername"]:
            objectId = ifeature["object_id"]
            request = QC.QgsFeatureRequest().setFilterExpression('"id" = ' + str(objectId))
            ifeature = UC.featureRequest(drawLayer, request)
            if ifeature:
                formeleNaam = ifeature["formelenaam"]
                self.run_object(formeleNaam, objectId)
        #if another layer is identified there is no object that can be determined, so a message is send to the user
        else:
            MSG.showMsgBox('noidentifiedobject')
        self.identifyTool.geomIdentified.disconnect()

    def run_bouwlagen(self, objectId, new):
        """start objectgegevens widget"""
        if not self.pandwidget:
            vbox = PQtW.QVBoxLayout() 
            self.pandwidget = OPG.oivPandWidget(self, objectId)
            vbox.addWidget(self.pandwidget)
            self.bouwlaagFrame.setLayout(vbox)
        QC.QgsExpressionContextUtils.setProjectVariable(QC.QgsProject.instance(), 'selected_bagpand', str(objectId))
        self.pandwidget.pand_id.setText(str(objectId))
        self.pandwidget.initUI()
        self.bouwlaagFrame.setVisible(True)
        self.iface.actionPan().trigger()

    def run_object(self, formeleNaam, objectId):
        """start repressief object widget"""
        if not self.repressiefObjectWidget:
            vbox = PQtW.QVBoxLayout()
            self.repressiefObjectWidget = ORO.oivRepressiefObjectWidget(self, objectId, formeleNaam)
            vbox.addWidget(self.repressiefObjectWidget)
            self.objectFrame.setLayout(vbox)
        self.repressiefObjectWidget.object_id.setText(str(objectId))
        self.repressiefObjectWidget.formelenaam.setText(formeleNaam)
        self.objectFrame.setVisible(True)
        #self.run_identify_terrein()

    def run_new_object(self, objectId, bron, bron_tbl):
        """start new object widget, eventhough passing trough the tools to objectgegevens widget"""
        objectNieuwWidget = OON.oivObjectNieuwWidget(self, objectId, bron, bron_tbl)
        self.iface.addDockWidget(QT.getWidgetType(), objectNieuwWidget)
        self.iface.actionPan().trigger()
        objectNieuwWidget.show()
        self.close()
        
    def run_info_of_interest(self):
        """start objectgegevens widget"""
        self.handleDoneBtn(True)
        self.done.setVisible(False)
        self.done_png.setVisible(False)
        if not self.parent.interestWidget:
            self.parent.interestWidget = oivInfoOfInterestTekenWidget(self)
            self.statusregelinfoOfInterest.setText(STATUSRGL["info_of_interest"]["toggletab"])   
        UG.set_symbol_size_visible(self, True)
        self.parent.interestWidget.drawbuttonframe.setVisible(True)                                             
        self.show_subwidget(self.parent.interestWidget)

    def show_subwidget(self, widget=None):
        self.tabWidget.setTabVisible(PC.TAB_TERREIN, False)
        self.tabWidget.setTabVisible(PC.TAB_VERDIEPING, False)  
        self.tabWidget.setTabVisible(PC.TAB_SUB, True)
        if widget:
            self.tabWidget.addTab(widget, '')
        self.tabWidget.setCurrentIndex(PC.TAB_SUB)

    def close_basewidget(self):
        """close plugin and re-activate toolbar combobox"""
        self.close()
        self.parent.set_layer_subset_toolbar()
        self.parent.toolbar.setEnabled(True)
        self.parent.projCombo.setEnabled(True)
        self.parent.checkVisibility = False
