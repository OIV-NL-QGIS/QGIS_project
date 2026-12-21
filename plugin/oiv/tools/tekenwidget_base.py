"""gedeelde functionaliteit voor de tekenwidgets (verdieping, object, info of interest)"""
import copy

import qgis.PyQt.QtCore as PQtC
import qgis.PyQt.QtWidgets as PQtW
from qgis.PyQt.QtGui import QIcon

from ..helpers import utils_gui as UG


class TekenWidgetMixin:
    """basisfunctionaliteit voor de tekenwidgets; subklassen zetten de drie attributen"""

    configTable = None      # naam van de config-tabel in configDB.db
    actionDict = None       # lege knoppenstructuur uit constants.py
    tabWidgetName = None    # objectnaam van de QTabWidget in het .ui-bestand

    def init_draw_buttons(self):
        """lees de acties uit de config en bouw de tekenknoppen op"""
        actionList = copy.deepcopy(self.actionDict)
        actionList, self.editableLayerNames, self.moveLayerNames, self.snapSymbols, self.anchorPoints = \
            UG.get_actions(self.configTable, actionList)
        self.initActions(actionList)
        self.after_init_actions()

    def after_init_actions(self):
        """haakje voor subklassen; standaard niets"""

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
