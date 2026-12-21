"""main file that's get evrything moving"""
import os

import qgis.PyQt.QtCore as PQtC
import qgis.PyQt.QtGui as PQtG
import qgis.PyQt.QtWidgets as PQtW
import qgis.core as QC
import qgis.gui as QG
from .helpers import qt_helper as QT
from .helpers import messages as MSG
from .helpers import configdb_helper as CH
from .helpers.constants import PLUGIN, PAND
from .helpers import utils_gui as UG
from .helpers import utils_core as UC
from . import oiv_base_widget as OB
from . import oiv_config as OC
from .tools import identifyTool as IT
from .tools import snappointTool as ST
from .tools import movepointTool as MT
from .tools import selectTool as PS
from .tools import mapTool as CT

# iconen en symbolen rechtstreeks uit config_files laden via het voorvoegsel 'oiv:'
PQtC.QDir.setSearchPaths('oiv', [os.path.join(os.path.dirname(__file__), 'config_files')])


class oiv(PQtW.QWidget):
    """initialize class attributes"""

    action = None
    toolbar = None
    projCombo = None
    basewidget = None
    configWidget = None
    drawLayer = None
    bagNode = None
    projComboAction = None
    checkVisibility = False
    tekenWidget = None
    tekenObjectWidget = None
    interestWidget = None

    def __init__(self, iface):
        super(oiv, self).__init__()
        self.iface = iface
        self.canvas = self.iface.mapCanvas()
        self.identifyTool = IT.IdentifyGeometryTool(self.canvas)
        self.pinTool = QG.QgsMapToolEmitPoint(self.canvas)
        self.pointTool = ST.SnapPointTool(self.canvas)
        self.selectTool = IT.SelectTool(self.canvas)
        self.polygonSelectTool = PS.PolygonSelectTool(self.canvas)
        self.drawTool = CT.CaptureTool(self.canvas)
        self.moveTool = MT.MovePointTool(self.canvas)

    def initGui(self):
        """init actions plugin"""
        self.toolbar = self.iface.addToolBar(PLUGIN["name"])
        self.action = PQtW.QAction(PQtG.QIcon(PLUGIN["icon"]), PLUGIN["name"], self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.toolbar.addAction(self.action)
        self.iface.addPluginToMenu(PLUGIN["menulocation"], self.action)
        self.configAction = PQtW.QAction(PQtG.QIcon(PLUGIN["settingsicon"]), PLUGIN["settingsname"], self.iface.mainWindow())
        self.configAction.triggered.connect(self.run_config)
        self.iface.addPluginToMenu(PLUGIN["menusettingslocation"], self.configAction)
        # add label to toolbar
        label = PQtW.QLabel()
        self.toolbar.addWidget(label)
        label.setText(PLUGIN["toolbartext"])
        # init dropdown to switch floors
        self.projCombo = PQtW.QComboBox(self.iface.mainWindow())
        verdiepingen = PAND["verdiepingen"]
        minVerdieping = verdiepingen["min"]
        maxVerdieping = verdiepingen["max"]
        for i in range(maxVerdieping - minVerdieping + 1):
            if maxVerdieping - i == 0:
                init_index = i
            self.projCombo.addItem(str(maxVerdieping - i))
        self.projComboAction = self.toolbar.addWidget(self.projCombo)
        self.projCombo.setFixedWidth(100)
        self.projCombo.setMaxVisibleItems(30)
        self.projCombo.setCurrentIndex(init_index)
        # connect to set layer subset if the index is changed
        self.projCombo.currentIndexChanged.connect(self.set_layer_subset_toolbar)

    def unload(self):
        """remove the plugin menu item and remove the widgets"""
        pluginTools = (self.identifyTool, self.pinTool, self.pointTool, self.selectTool,
                       self.polygonSelectTool, self.drawTool, self.moveTool)
        if self.canvas.mapTool() in pluginTools:
            self.canvas.unsetMapTool(self.canvas.mapTool())
        if self.configWidget:
            self.iface.removeDockWidget(self.configWidget)
            self.configWidget.deleteLater()
            self.configWidget = None
        if self.basewidget:
            self.iface.removeDockWidget(self.basewidget)
            self.basewidget.deleteLater()
            self.basewidget = None
        self.iface.removePluginMenu(PLUGIN["menulocation"], self.action)
        self.iface.removePluginMenu(PLUGIN["menusettingslocation"], self.configAction)
        self.projCombo.currentIndexChanged.disconnect()
        self.action.triggered.disconnect()
        self.configAction.triggered.disconnect()
        self.iface.mainWindow().removeToolBar(self.toolbar)
        self.toolbar.deleteLater()
        self.toolbar = None
        self.checkVisibility = None

    def set_layer_subset_toolbar(self):
        """laag filter aanpassen naar de geselecteerd verdieping"""
        subString = "verdieping = " + str(self.projCombo.currentText())
        UG.set_layer_substring(subString)

    def run_config(self):
        if self.configWidget:
            self.iface.removeDockWidget(self.configWidget)
            self.configWidget.deleteLater()
        self.configWidget = OC.oivConfigWidget(self)
        self.iface.addDockWidget(QT.getWidgetType(), self.configWidget)
        self.configWidget.show()

    def get_db_version(self):
        """lees db_versie uit de laag 'applicatie', 0 als dat niet lukt"""
        layer = UC.getlayer_byname('applicatie')
        if layer is None:
            return 0
        request = QC.QgsFeatureRequest().setFilterExpression('"id" = 1')
        ifeature = UC.featureRequest(layer, request, mandatory=False)
        if ifeature is None:
            return 0
        try:
            return int(ifeature["db_versie"])
        except (TypeError, ValueError, KeyError):
            return 0

    def run(self):
        """run the plugin, if project is not OIV object, deactivate plugin when clicked on icon"""
        project = QC.QgsProject.instance()
        projectTest = str(QC.QgsExpressionContextUtils.projectScope(project).variable('project_title'))
        dbVersion = self.get_db_version()
        if 'Objecten' not in projectTest:
            self.toolbar.setEnabled(False)
            self.action.setEnabled(False)
        elif not PLUGIN["compatibleDbVersion"]["min"] <= dbVersion <= PLUGIN["compatibleDbVersion"]["max"]:
            MSG.showMsgBox('invaliddatabaseversion')
            self.toolbar.setEnabled(False)
            self.action.setEnabled(False)
        elif CH.get_config_layer() is None:
            MSG.showMsgBox('noconfiglayer')
            self.toolbar.setEnabled(False)
            self.action.setEnabled(False)
        else:
            if not self.basewidget:
                self.basewidget = OB.oivBaseWidget(self)
            subString = "verdieping = 0"
            UG.set_layer_substring(subString)
            index = self.projCombo.findText('0', PQtC.Qt.MatchFixedString)
            if index >= 0:
                self.projCombo.setCurrentIndex(index)
            self.iface.addDockWidget(QT.getWidgetType(), self.basewidget)
            self.basewidget.show()
            self.toolbar.setEnabled(False)
            self.projCombo.setEnabled(False)
            self.checkVisibility = True
