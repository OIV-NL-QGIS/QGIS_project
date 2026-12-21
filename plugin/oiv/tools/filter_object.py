"""filter on type of repressief object"""
import qgis.PyQt.QtCore as PQtC

from ..helpers import utils_core as UC
from ..helpers import configdb_helper as CH
from ..helpers import constants as PC

def init_filter_section(wdgt):
    wdgt.filterframe.setVisible(not wdgt.filterframe.isVisible())
    wdgt.objecttype.clear()
    wdgt.objecttype.addItems(PC.OBJECT["objecttypes"])
    set_current_date(wdgt)

def set_current_date(wdgt):
    now = PQtC.QDateTime.currentDateTime()
    wdgt.datum_vanaf.setDateTime(now)
    wdgt.datum_tot.setDateTime(now)

def set_object_filter(wdgt):
    filters = []
    if wdgt.checkVanaf.isChecked():
        filters.append("(datum_geldig_vanaf >= '{}' OR datum_geldig_vanaf IS NULL)".format(wdgt.datum_vanaf.date().toPyDate()))
    if wdgt.checkTot.isChecked():
        filters.append("(datum_geldig_tot < '{}' OR datum_geldig_tot IS NULL)".format(wdgt.datum_tot.date().toPyDate()))
    if wdgt.checkSoort.isChecked():
        filters.append("typeobject = '{}'".format(wdgt.objecttype.currentText()))
    layerNames = CH.get_childlayers(PC.OBJECT["configtable"], foreign_key='object_id')
    layerNames.insert(0, PC.OBJECT["objectlayername"])
    layerNames.insert(0, PC.OBJECT["objectwerkvoorraadlayername"])
    if filters:
        subString = ' AND '.join(filters)
    else:
        subString = ''
    for layerName in layerNames:
        if layerName != 'Alternatief bluswater':#TO_DO:alle lagen die geen objecten als parent hebben
            layer = UC.getlayer_byname(layerName)
            layer.setSubsetString(subString)
