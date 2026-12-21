"""lees de laagconfiguratie van OIV uit de projectlaag 'laagconfig' (tabel algemeen.plugin_laagconfig)"""
import qgis.core as QC

from . import constants as PC
from . import messages as MSG


def get_config_layer():
    """de laag met de laagconfiguratie, of None als die niet in het project staat"""
    layers = QC.QgsProject.instance().mapLayersByName(PC.CONFIGLAYERNAME)
    if layers:
        return layers[0]
    return None


def _value(value):
    """NULL uit de database omzetten naar None"""
    if value is None:
        return None
    if hasattr(value, 'isNull') and value.isNull():
        return None
    return value


def _get_features(expression):
    """config-features die voldoen aan de expressie, gesorteerd op id"""
    layer = get_config_layer()
    if layer is None:
        return []
    request = QC.QgsFeatureRequest().setFilterExpression(expression)
    request.addOrderBy('id')
    return list(layer.getFeatures(request))


def _as_dict(feature):
    return {field.name(): _value(feature[field.name()]) for field in feature.fields()}


def _equals(fieldName, value):
    return QC.QgsExpression.createFieldEqualityExpression(fieldName, value)


def get_layer_config(context, layerName, mandatory=True):
    """config van één laag als dict, of None als de laag er niet in staat (met melding als mandatory)"""
    features = _get_features(_equals('context', context) + ' AND ' + _equals('child_layer', layerName))
    if features:
        return _as_dict(features[0])
    if mandatory:
        MSG.showMsgBox('nolayerconfig', 'Laag: {} (context: {})'.format(layerName, context))
    return None


def get_layer_rows(context):
    """alle config-regels van een context als dicts, gesorteerd op id"""
    return [_as_dict(feat) for feat in _get_features(_equals('context', context))]


def get_childlayers(context, layertypes=None, foreign_key=None):
    """laagnamen uit de config van een context, optioneel gefilterd op layertype en foreign_key"""
    expression = _equals('context', context)
    if layertypes:
        expression += ' AND (' + ' OR '.join(_equals('layertype', lt) for lt in layertypes) + ')'
    if foreign_key:
        expression += ' AND ' + _equals('foreign_key', foreign_key)
    return [feat['child_layer'] for feat in _get_features(expression)]
