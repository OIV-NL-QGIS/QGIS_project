import os
import json
import qgis.core as QC  # pylint: disable=import-error
from ..helpers.utils_core import getlayer_byname


def plugin_settings(key1, key2=None):
    filename = os.path.join(os.path.dirname(__file__), PLUGIN["configdbpath"])
    with open(filename, 'r') as f:
        data = json.load(f)
    if key2:
        return data[key1][key2]
    return data[key1]


def write_plugin_settings(key1, newData):
    filename = os.path.join(os.path.dirname(__file__), PLUGIN["configdbpath"])
    with open(filename, 'r') as f:
        data = json.load(f)
    with open(filename, 'w') as f:
        data[key1] = newData
        json.dump(data, f)

def bagpand_layername():
    """naam van de BAG-pandenlaag die aan staat in de groep BAG; None als er geen aan staat"""
    group = QC.QgsProject.instance().layerTreeRoot().findGroup("BAG")
    if group:
        for child in group.findLayers():
            if child.isVisible():
                return child.layer().name()
    return None

OIV_VERSION = '3.7.8'

SYMBOLSIZE = ['klein', 'middel', 'groot']

SVG_REFERENCE = "tgn001_a"
SVG_REFERENCE_SIZE = 4.0

CONFIGLAYERNAME = "laagconfig"

PLUGIN = {
    "name": "OIV Objecten",
    "toolbartext": "OIV " + OIV_VERSION + " | Actieve verdieping: ",
    "compatibleDbVersion": {
        "min": 3708,
        "max": 3708
    },
    "menulocation": "&OIV Objecten",
    "settingsname": "Configure",
    "settingsicon": "oiv:png/settings.png",
    "menusettingslocation": "&OIV Objecten",
    "basewidget": "oiv_base_widget.ui",
    "icon": "oiv:png/oiv_plugin.png",
    "floaticon": "oiv:png/maximize.png",
    "helpicon": "oiv:png/help.png",
    "configdbpath": "../config_files/plugin_settings.json"
}

PAND = {
    "bagpandlayername": "BAG panden - ",
    "bouwlaaglayername": "Verdiepingen",
    "verdiepingen": {
        "min": -10,
        "max": 30
    },
    "configtable": "verdieping",
    "tekenwidgetui": "oiv_tekenen_widget.ui",
    "bouwlaagui": "oiv_bouwlaag_widget.ui",
    "pandui": "oiv_pandgegevens_widget.ui",
    "bagviewerurl": "https://bagviewer.kadaster.nl/lvbag/bag-viewer/#?searchQuery=",
    "werkvoorraadlayers": [
        "Werkvoorraad verdieping - punt",
        "Werkvoorraad verdieping - label",
        "Werkvoorraad verdieping - lijn",
        "Werkvoorraad verdieping - vlak",
        "Annotaties verdieping"],
}

WERKVOORRAAD = {
    "bouwlagenbinnenobjectlayername": "bouwlagen_binnen_object",
    "objectbinnenbouwlaaglayername": "object_binnen_bouwlaag",
    "verwerkenlayername": "werkvoorraad_verwerken",
    "tablelayertranslate": {
        "Werkvoorraad verdieping - punt": "mobiel_sync.werkvoorraad_symbool",
        "Werkvoorraad verdieping - label": "mobiel_sync.werkvoorraad_label",
        "Werkvoorraad verdieping - lijn": "mobiel_sync.werkvoorraad_lijn",
        "Werkvoorraad verdieping - vlak": "mobiel_sync.werkvoorraad_vlak",
        "Werkvoorraad object - punt": "mobiel_sync.werkvoorraad_symbool",
        "Werkvoorraad object - label": "mobiel_sync.werkvoorraad_label",
        "Werkvoorraad object - lijn": "mobiel_sync.werkvoorraad_lijn",
        "Werkvoorraad object - vlak": "mobiel_sync.werkvoorraad_vlak",
        "Annotaties verdieping" : "mobiel.annotaties",
        "Annotaties object" : "mobiel.annotaties",
    }    
}

OBJECT = {
    "objectlayername": "Objecten",
    "terreinlayername": "Object terrein",
    "objectbgtlayername": "Objecten BGT",
    "objectwerkvoorraadlayername": "Werkvoorraad objecten",
    "gridlayername": "Grid",
    "configtable": "object",
    "gridwidgetui": "oiv_create_grid_widget.ui",
    "objectnieuwwidgetui": "oiv_objectnieuw_widget.ui",
    "tekenwidgetui": "oiv_object_tekenen_widget.ui",
    "objectwidgetui": "oiv_repressief_object_widget.ui",
    "bgtviewerurl": "https://verbeterdekaart.kadaster.nl/#?",
    "werkvoorraadlayers": [
            'Werkvoorraad object - punt', 
            'Werkvoorraad object - label', 
            'Werkvoorraad object - lijn', 
            'Werkvoorraad object - vlak',
            'Annotaties object'],
    "nogeotables": ["aanwezig", "historie", "gebruiksfunctie", "bedrijfshulpverlening", "contactpersoon", "scenario", "veilighv_org"],
    "objecttypes": ["Evenement A", "Evenement B", "Evenement C", "Natuur", "Objecten", "Water", "Infrastructuur"],
}

INFO_INTEREST = {
    "configtable": "info_of_interest",
    "tekenwidgetui": "oiv_info_of_interest_tekenen_widget.ui",
    "layernames": ["Info of interest - Points", "Info of interest - Lines", "Info of interest - Labels"],
    "layergroup": "Info of interest"
}

# tabbladen van de basiswidget (oiv_base_widget.ui)
TAB_TERREIN = 0
TAB_VERDIEPING = 1
TAB_START = 2
TAB_INFO_OF_INTEREST = 3
# tabbladen die tijdens het werken worden toegevoegd (addTab)
TAB_SUB = 4       # eerste niveau: pandgegevens, repressief object, info of interest
TAB_SUBSUB = 5    # tweede niveau: formulier vanuit een tekenwidget

HELPURL = {
    "basewidgethelp": "https://github.com/OIV-NL-QGIS/OIV_project/wiki",
    "objectnieuwhelp": "https://github.com/OIV-NL-QGIS/OIV_project/wiki",
    "repressiefobjecthelp": "https://github.com/OIV-NL-QGIS/OIV_project/wiki",
    "objecttekenenhelp": "https://github.com/OIV-NL-QGIS/OIV_project/wiki",
    "objectgridhelp": "https://github.com/OIV-NL-QGIS/OIV_project/wiki",
    "objectimporthelp": "https://github.com/OIV-NL-QGIS/OIV_project/wiki",
    "pandhelp": "https://github.com/OIV-NL-QGIS/OIV_project/wiki",
    "bouwlaaghelp": "https://github.com/OIV-NL-QGIS/OIV_project/wiki",
    "bouwlaagtekenenhelp": "https://github.com/OIV-NL-QGIS/OIV_project/wiki",
    "bouwlaagimporthelp": "https://github.com/OIV-NL-QGIS/OIV_project/wiki"
}

STATUSRGL = {
    "start" : "Selecteer tab Terrein of Verdieping",
    "object": {
        "toggletab": "Object: klik voor nieuw gebouw op BAG-pand, anders op bgt-terrein, voor bestaand op repressief object symbool of terrein.",

    },
    "verdieping": {
        "toggletab": "Verdieping: klik voor nieuw op (roze) bag-pand, voor bestaand op (gele) Verdieping.",
  
    },
    "info_of_interest": {
        "toggletab": "Let op: U tekent nu buiten het IMROI model om."
    }
}

ACTIONDICTOBJECT = {
    "Algemeen": {    
        "Bereikbaarheid" : [],
        "Dreiging": [],
        "Opstelplaats": [],
        "Point of interest": [],
        "Scenario": [],
        "Toegang": [],
        "Veiligheidsvoorzieningen": [],
        "Waterwinning": [],
        "Label": [],
        "Lijn": [],
        "Vlak": []
    }, 
    "Evenement": {
        "Bereikbaarheid" : [],
        "Dreiging": [],
        "Opstelplaats": [],
        "Point of interest": [],
        "Scenario": [],
        "Toegang": [],
        "Veiligheidsvoorzieningen": [],
        "Waterwinning": [],
        "Label": [],
        "Lijn": [],
        "Vlak": []        
    },
    "Gebouw": {
        "Bereikbaarheid" : [],
        "Dreiging": [],
        "Opstelplaats": [],
        "Point of interest": [],
        "Scenario": [],
        "Toegang": [],
        "Veiligheidsvoorzieningen": [],
        "Waterwinning": [],
        "Label": [],
        "Lijn": [],
        "Vlak": []        
    }, 
    "Infrastructuur": {
        "Bereikbaarheid" : [],
        "Dreiging": [],
        "Opstelplaats": [],
        "Point of interest": [],
        "Scenario": [],
        "Toegang": [],
        "Veiligheidsvoorzieningen": [],
        "Waterwinning": [],
        "Label": [],
        "Lijn": [],
        "Vlak": []        
    }, 
    "Natuur": {
        "Bereikbaarheid" : [],
        "Dreiging": [],
        "Opstelplaats": [],
        "Point of interest": [],
        "Scenario": [],
        "Toegang": [],
        "Veiligheidsvoorzieningen": [],
        "Waterwinning": [],
        "Label": [],
        "Lijn": [],
        "Vlak": []        
    }, 
    "Water": {
        "Bereikbaarheid" : [],
        "Dreiging": [],
        "Opstelplaats": [],
        "Point of interest": [],
        "Scenario": [],
        "Toegang": [],
        "Veiligheidsvoorzieningen": [],
        "Waterwinning": [],
        "Label": [],
        "Lijn": [],
        "Vlak": []        
    }
}

ACTIONDICTBOUWLAAG = {
    "Verdieping": {    
        "Bereikbaarheid" : [],
        "Dreiging": [],
        "Opstelplaats": [],
        "Point of interest": [],
        "Scenario": [],
        "Toegang": [],
        "Veiligheidsvoorzieningen": [],
        "Waterwinning": [],
        "Label": [],
        "Lijn": [],
        "Vlak": []
    }
}

ACTIONDICTIOI = {
    "Algemeen": {    
        "Point of interest": [],
        "Waterwinning": [],
        "Label": [],
        "Lijn": [],
        "Vlak": []
    }
}