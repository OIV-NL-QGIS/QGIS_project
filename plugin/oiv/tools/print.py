import os
import qgis.core as QC
import qgis.PyQt.QtCore as PQtC
from qgis.PyQt.QtXml import QDomDocument


from ..helpers import utils_core as UC
from ..helpers import messages as MSG
from ..helpers import constants as PC

def load_composer(output_folder, objectOfBouwlaag, fileName, byWhichLayer, rotation, legenda):
    layoutName = None
    reply = check_if_file_exists(output_folder, fileName)
    suffix = ''
    if legenda:
        suffix = '_legenda'
    if reply == 'resume':
        project = QC.QgsProject.instance()
        if objectOfBouwlaag == 'object':
            layoutName = 'print_object_pdf_A4' + suffix
        else:
            layoutName = 'print_bouwlagen_pdf_A4' + suffix
        layout, atlas = load_layout(layoutName, project, byWhichLayer, rotation, legenda)
        rep = print_atlas(layout, atlas, output_folder, fileName)
        return rep, output_folder
    elif reply == 'stop':
        return 'print_canceld', ''


def print_atlas(layout, atlas, output_folder, fileName):
    if atlas.beginRender():
        try:
            while atlas.next():
                exporter = QC.QgsLayoutExporter(layout)
                settings = QC.QgsLayoutExporter.PdfExportSettings()
                # Renderflags voor QGIS 3.40 en 3.44+
                if QC.Qgis.QGIS_VERSION_INT >= 34400:
                    flags = (
                        QC.Qgis.LayoutRenderFlag.HideCoverageLayer |
                        QC.Qgis.LayoutRenderFlag.Antialiasing |
                        QC.Qgis.LayoutRenderFlag.UseAdvancedEffects
                    )
                else:
                    flags = (
                        QC.QgsLayoutRenderContext.FlagHideCoverageLayer |
                        QC.QgsLayoutRenderContext.FlagAntialiasing |
                        QC.QgsLayoutRenderContext.FlagUseAdvancedEffects
                    )
                settings.flags = flags
                filePath = output_folder + '/' + fileName + '.pdf'
                exporter.exportToPdf(filePath, settings)
        finally:
            atlas.endRender()
    return "print_finished"


def check_if_file_exists(output_folder, fileName):
    fileName = fileName + '.pdf'
    filePath = output_folder + '/' + fileName
    if os.path.isfile(filePath):
        reply = MSG.showMsgBox('fileAlreadyExists')
        if reply:
            try:
                os.remove(filePath)
                return 'resume'
            except OSError: 
                return 'stop'
        else:
            return 'stop'
    else:
        return 'resume'

def load_layout(layoutName, project, byWhichLayer, rotation, legenda):
    layout = QC.QgsPrintLayout(project)
    if byWhichLayer == 'polygon':
        coverageLayer = UC.getlayer_byname('tempPrintCoverage')
    else:
        coverageLayer = UC.getlayer_byname(PC.OBJECT["terreinlayername"])
    absolutePath = project.readPath("./")
    templateFile = absolutePath + '/qpt/' + layoutName + '.qpt'
    with open(templateFile) as f:
        templateContent = f.read()
    f.close()
    doc = QDomDocument()
    doc.setContent(templateContent)
    items, ok = layout.loadFromTemplate(doc, QC.QgsReadWriteContext())
    for item in layout.items():
        try:
            if item.id() == 'legenda':
                item.setPicturePath(absolutePath + '/qpt/' + legenda + '_legenda.pdf')
        except:
            None
        if isinstance(item, QC.QgsLayoutItemMap):
            item.setMapRotation(rotation)
    atlas = layout.atlas()
    atlas.setCoverageLayer(coverageLayer)
    atlas.filterFeatures()
    atlas.updateFeatures()
    return layout, atlas

def create_temp_print_layer(identifier):
    tempPrintLayer = QC.QgsVectorLayer("Polygon?crs=epsg:28992", "tempPrintCoverage", "memory")
    field1 = QC.QgsField(identifier, PQtC.QVariant.Int)
    field2 = QC.QgsField('formelenaam', PQtC.QVariant.String)
    field3 = QC.QgsField('verdieping', PQtC.QVariant.Int)
    tempPrintLayer.dataProvider().addAttributes([field1, field2, field3])
    tempPrintLayer.updateFields()
    QC.QgsProject.instance().addMapLayer(tempPrintLayer, True)
    return tempPrintLayer
