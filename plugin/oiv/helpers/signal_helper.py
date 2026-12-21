"""veilig koppelen en loskoppelen van Qt-signalen"""


def safe_disconnect(signal, slot=None):
    """koppel slot (of alles) los van signal; geen fout als er niets gekoppeld is"""
    try:
        if slot is None:
            signal.disconnect()
        else:
            signal.disconnect(slot)
    except (TypeError, RuntimeError):
        pass


def connect_once(signal, slot):
    """koppel slot aan signal en zorg dat het er maar één keer aan hangt"""
    safe_disconnect(signal, slot)
    signal.connect(slot)
