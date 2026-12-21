"""werkvoorraad lezen en verwerken via de lagen in het project"""
import qgis.core as QC
from ..helpers import constants as PC
from ..helpers import messages as MSG
from ..helpers import utils_core as UC


def _get_layer(key):
    layerName = PC.WERKVOORRAAD[key]
    layer = UC.getlayer_byname(layerName)
    if layer is None:
        MSG.showMsgBox('nolayer', layerName)
    return layer


def _get_features(key, fieldName, value):
    layer = _get_layer(key)
    if layer is None:
        return []
    request = QC.QgsFeatureRequest().setFilterExpression(
        QC.QgsExpression.createFieldEqualityExpression(fieldName, value))
    return list(layer.getFeatures(request))


def get_bouwlagen(objectId):
    """verdiepingen met werkvoorraad binnen het object"""
    return [feat["verdieping"] for feat in _get_features("bouwlagenbinnenobjectlayername", "object_id", int(objectId))]


def check_object_mods(pandId):
    """is er werkvoorraad voor het object/terrein bij dit pand"""
    return len(_get_features("objectbinnenbouwlaaglayername", "pand_id", str(pandId))) > 0


def verwerk_werkvoorraad(werkvoorraadTable, werkvoorraad_id, accepted, conflict_actie=None):
    """verwerk één werkvoorraadregel via de view werkvoorraad_verwerken (trigger roept de procedure aan)"""
    layer = _get_layer("verwerkenlayername")
    if layer is None:
        return False
    feature = QC.QgsFeature(layer.fields())
    feature["werkvoorraad_id"] = int(werkvoorraad_id)
    feature["tabel"] = werkvoorraadTable
    feature["accepted"] = bool(accepted)
    feature["conflict_actie"] = conflict_actie
    return UC.write_layer(layer, feature, check=False) is not None
