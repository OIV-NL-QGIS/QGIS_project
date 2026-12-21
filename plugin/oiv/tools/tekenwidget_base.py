"""gedeelde functionaliteit voor de tekenwidgets (verdieping, object, info of interest)"""
import copy

import qgis.PyQt.QtCore as PQtC
import qgis.PyQt.QtWidgets as PQtW
from qgis.PyQt.QtGui import QIcon

from ..helpers import utils_core as UC
from ..helpers import utils_gui as UG
from . import editFeature as EF


class TekenWidgetMixin:
    """basisfunctionaliteit voor de tekenwidgets; subklassen zetten de drie attributen"""

    configTable = None      # naam van de config-tabel in configDB.db
    actionDict = None       # lege knoppenstructuur uit constants.py
    tabWidgetName = None    # objectnaam van de QTabWidget in het .ui-bestand
    selectToolLayerName = None  # laag die de select- en verplaatstool gebruiken voor coördinaten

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
            self.baseWidget.tabWidget.setTabVisible(4, False)
            self.baseWidget.tabWidget.addTab(widget, '')
            self.baseWidget.tabWidget.setCurrentIndex(5)
        else:
            self.baseWidget.tabWidget.setTabVisible(4, True)
            self.baseWidget.tabWidget.setCurrentIndex(4)
            self.baseWidget.tabWidget.removeTab(5)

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
