"""gedeelde onderdelen van de importschermen (verdieping en object)"""
from osgeo import ogr
import qgis.PyQt.QtCore as PQtC
import qgis.PyQt.QtWidgets as PQtW
import qgis.core as QC

IMPORT_CRS = 'EPSG:28992'
IMPORT_FILTER = "AutoCad (*.dxf);;Shape (*.shp);;GeoPackage (*.gpkg)"


def choose_import_file():
    """laat de gebruiker een DXF-, Shape- of GeoPackage-bestand kiezen; '' bij annuleren"""
    return PQtW.QFileDialog.getOpenFileName(None, "Selecteer bestand:", None, IMPORT_FILTER)[0]


def open_import_layer(importFile, dxfGeometryType=None):
    """ogr-laag van het importbestand met CRS 28992, of None bij annuleren of een ongeldige laag

    dxfGeometryType: 'Point', 'LineString' of 'Polygon', alleen nodig bij een DXF-bestand
    """
    lowerName = importFile.lower()
    if lowerName.endswith('.dxf'):
        source = importFile + "|layername=entities|geometrytype=" + dxfGeometryType
    elif lowerName.endswith('.gpkg'):
        layerNames = [lyr.GetName() for lyr in ogr.Open(importFile)]
        layerName, ok = GpkgDialog.getLayerName(layerNames)
        if not ok:
            return None
        source = importFile + "|layername={}".format(layerName)
    else:
        source = importFile
    layer = QC.QgsVectorLayer(source, "import", "ogr")
    if not layer.isValid():
        return None
    layer.setCrs(QC.QgsCoordinateReferenceSystem(IMPORT_CRS))
    return layer


class GpkgDialog(PQtW.QDialog):
    """laat de gebruiker de te importeren laag uit een GeoPackage kiezen"""

    def __init__(self, layerNames, parent=None):
        super(GpkgDialog, self).__init__(parent)
        self.setWindowTitle("Kies de laag die u wilt importeren")
        qlayout = PQtW.QVBoxLayout(self)
        self.qComboA = PQtW.QComboBox(self)
        self.qComboA.addItems(layerNames)
        self.qComboA.setFixedWidth(300)
        self.qComboA.setMaxVisibleItems(30)
        qlayout.addWidget(self.qComboA)
        buttons = PQtW.QDialogButtonBox(
            PQtW.QDialogButtonBox.Ok | PQtW.QDialogButtonBox.Cancel,
            PQtC.Qt.Horizontal, self)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        qlayout.addWidget(buttons)

    @staticmethod
    def getLayerName(layerNames, parent=None):
        """gekozen laagnaam en of de gebruiker op OK heeft geklikt"""
        dialog = GpkgDialog(layerNames, parent)
        result = dialog.exec_()
        return (dialog.qComboA.currentText(), result == PQtW.QDialog.Accepted)
