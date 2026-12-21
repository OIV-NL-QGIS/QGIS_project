"""create new repressief object"""
import os

from qgis.PyQt import uic
import qgis.PyQt.QtWidgets as PQtW
import qgis.core as QC

from ..helpers import utils_core as UC
from ..helpers import qt_helper as QT
from ..helpers import messages as MSG
from ..helpers import configdb_helper as CH
from ..helpers import constants as PC
from ..helpers import signal_helper as SH

FORM_CLASS, _ = uic.loadUiType(os.path.join(
    os.path.dirname(__file__), PC.OBJECT["objectnieuwwidgetui"]))


class oivObjectNieuwWidget(PQtW.QDockWidget, FORM_CLASS):

    drawLayer = None

    def __init__(self, parent=None, objectId=None, bron=None, bronTbl=None):
        """Constructor."""
        super(oivObjectNieuwWidget, self).__init__(parent)
        self.setupUi(self)
        self.parent = parent
        self.iface = parent.iface
        self.canvas = parent.canvas
        self.identificatienummer.setText(str(objectId))
        self.bron.setText(str(bron))
        self.bron_table.setText(str(bronTbl))
        self.initUI()

    def initUI(self):
        self.opslaan.clicked.connect(self.run_tekenen)
        self.terug.clicked.connect(self.close_objectnieuw_show_base)
        titleBar = QT.getTitleBar()
        self.setTitleBarWidget(titleBar)

    def close_objectnieuw_show_base(self):
        self.opslaan.clicked.disconnect()
        self.terug.clicked.disconnect()
        SH.safe_disconnect(self.parent.pinTool.canvasClicked, self.place_feature)
        self.close()
        self.parent.show()
        self.iface.removeDockWidget(self)
        self.deleteLater()

    def run_tekenen(self):
        '''place new object (i-tje)'''
        if self.bron.text() == 'BAG':
            runLayer = PC.OBJECT["objectlayername"]
        else:
            runLayer = PC.OBJECT["objectbgtlayername"]
        self.drawLayer = UC.getlayer_byname(runLayer)
        self.canvas.setMapTool(self.parent.pinTool)
        self.parent.pinTool.canvasClicked.connect(self.place_feature)

    # construct the feature and save
    def place_feature(self, point):
        childFeature = QC.QgsFeature()
        objectLayer = UC.getlayer_byname(PC.OBJECT["objectlayername"])
        # set geometry from the point clicked on the canvas
        childFeature.setGeometry(QC.QgsGeometry.fromPointXY(point))
        foreignKey = self.identificatienummer.text()
        buttonCheck, formeleNaam = self.get_attributes(foreignKey, childFeature)
        # return of new created feature id
        if buttonCheck != 'Cancel':
            UC.write_layer(self.drawLayer, childFeature)
            objectLayer.updateExtents()
            self.close_objectnieuw_show_base()
        else:
            self.iface.actionPan().trigger()
        SH.safe_disconnect(self.parent.pinTool.canvasClicked)

    def get_attributes(self, foreignKey, childFeature):
        '''get the right attributes from user'''
        attrs = CH.get_layer_config(PC.OBJECT["configtable"], self.drawLayer.name())
        labelTekst = UC.user_input_label(attrs["label_required"], attrs["question"])
        if labelTekst != 'Cancel':
            fields = self.drawLayer.fields()
            childFeature.initAttributes(fields.count())
            childFeature.setFields(fields)
            if attrs["input_label"]:
                childFeature[attrs["input_label"]] = labelTekst
            if attrs["foreign_key"]:
                childFeature[attrs["foreign_key"]] = foreignKey
            childFeature["bron"] = self.bron.text()
            childFeature["bron_tabel"] = self.bron_table.text()
            return childFeature, labelTekst
        else:
            return 'Cancel', None

    def run_objectgegevens(self, formeleNaam, objectId):
        """continue to existing object woth the newly created feature and already searched address"""
        self.parent.run_object(formeleNaam, objectId)
        self.iface.actionPan().trigger()
        self.close()
