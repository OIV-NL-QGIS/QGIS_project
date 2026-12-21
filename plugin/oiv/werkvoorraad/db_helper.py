import psycopg2
from configparser import ConfigParser
from psycopg2.extras import RealDictCursor
import qgis.core as QC
from ..helpers import constants as PC
from ..helpers import configdb_helper as CH
from ..helpers import messages as MSG
from ..helpers import utils_core as UC

def setup_postgisdb_connection():
    """setup the postgis database connection"""
    conn = None
    cursor = None
    try:
        config = ConfigParser()
        #filePath = QC.QgsProject.instance().readPath("./")
        filePath = "C:/programdata/oiv"
        fileName = filePath + '/pg_service.conf'
        config.read_file(open(fileName))
        dbName = config.get('oiv', 'dbname')
        user = config.get('oiv', 'user')
        passw = config.get('oiv', 'password')
        host = config.get('oiv', 'host')
        port = config.get('oiv', 'port')
        connString = "dbname={} user={} password={} host={} port={}".format(dbName, user, passw, host, port)
        conn = psycopg2.connect(connString)
        cursor = conn.cursor(cursor_factory=RealDictCursor)
    except:  # pylint: disable=bare-except
        MSG.showMsgBox('nodbconnection')
    return conn, cursor

def close_db_connection(cursor, conn):
    """when ready, close the database connection"""
    if cursor:
        cursor.close()
    if conn:
        conn.close()

def get_bouwlagen(objectId):
    verdiepingen = []
    conn, cursor = setup_postgisdb_connection()
    if cursor is None:
        return verdiepingen
    query = 'SELECT verdieping FROM mobiel_sync.bouwlagen_binnen_object WHERE object_id = {};'.format(int(objectId))
    cursor.execute(query)
    verdiepingTuple = cursor.fetchall()
    if verdiepingTuple:
        verdiepingen = [tup["verdieping"] for tup in verdiepingTuple]
    close_db_connection(cursor, conn)
    return verdiepingen

def check_object_mods(objectId):
    answer = False
    conn, cursor = setup_postgisdb_connection()
    if cursor is None:
        return answer
    query = "SELECT object_id FROM mobiel_sync.object_binnen_bouwlaag WHERE pand_id = '{}';".format(objectId)
    cursor.execute(query)
    objectTuple = cursor.fetchall()
    if objectTuple:
        answer = True
    close_db_connection(cursor, conn)
    return answer

def verwerk_werkvoorraad(werkvoorraadTable, werkvoorraad_id, accepted, conflict_actie=None):
    conn, cursor = setup_postgisdb_connection()
    if cursor is None:
        return False
    try:
        query = """
            CALL mobiel_sync.verwerk_werkvoorraad(%s, %s, %s, %s);
        """
        cursor.execute(query, (werkvoorraadTable, werkvoorraad_id, accepted, conflict_actie))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        close_db_connection(cursor, conn)
    return True
