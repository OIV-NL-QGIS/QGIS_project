import qgis.PyQt.QtCore as PQtC
import qgis.PyQt.QtWidgets as PQtW
from qgis.PyQt.QtGui import QIcon

class MultiEditDialog(PQtW.QDialog):
    def __init__(self, parent=None):
        super(MultiEditDialog, self).__init__(parent)
        self.setWindowTitle("Multi verwijderen, roteren of verplaatsen")
        qlayout = PQtW.QVBoxLayout(self)
        self.qlineA = PQtW.QLabel(self)
        self.qRadioBtnMove = PQtW.QRadioButton(self)
        self.qRadioBtnRotate = PQtW.QRadioButton(self)
        self.qRadioBtnDelete = PQtW.QRadioButton(self)
        self.qRadioBtnMove.toggled.connect(self.update_ok_button)
        self.qRadioBtnRotate.toggled.connect(self.update_ok_button)
        self.qRadioBtnDelete.toggled.connect(self.update_ok_button)
        self.qlineA.setText("Selecteer de knop met wat u wilt doen")
        self.qRadioBtnMove.setToolTip("Verplaatsen")
        self.qRadioBtnMove.setText("Verplaatsen")
        self.qRadioBtnRotate.setToolTip("Draaien")
        self.qRadioBtnRotate.setText("Draaien")
        self.qRadioBtnDelete.setToolTip("Verwijderen")
        self.qRadioBtnDelete.setText("Verwijderen")
        self.qRadioBtnMove.setIcon(QIcon(':/plugins/oiv/config_files/png/move.png'))
        self.qRadioBtnRotate.setIcon(QIcon(':/plugins/oiv/config_files/png/rotate.png'))
        self.qRadioBtnDelete.setIcon(QIcon(':/plugins/oiv/config_files/png/delete.png'))
        self.qRadioBtnMove.setIconSize(PQtC.QSize(32,32))
        self.qRadioBtnRotate.setIconSize(PQtC.QSize(32,32))
        self.qRadioBtnDelete.setIconSize(PQtC.QSize(32,32))
        qlayout.addWidget(self.qlineA)
        qlayout.addWidget(self.qRadioBtnMove)
        qlayout.addWidget(self.qRadioBtnRotate)
        qlayout.addWidget(self.qRadioBtnDelete)
        buttons = PQtW.QDialogButtonBox(
            PQtW.QDialogButtonBox.Ok | PQtW.QDialogButtonBox.Cancel,
            PQtC.Qt.Horizontal, self)
        buttons.button(PQtW.QDialogButtonBox.Ok).setEnabled(False)
        self.buttons = buttons
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        qlayout.addWidget(buttons)

    def update_ok_button(self):
        self.buttons.button(PQtW.QDialogButtonBox.Ok).setEnabled(
            self.qRadioBtnMove.isChecked() or
            self.qRadioBtnRotate.isChecked() or
            self.qRadioBtnDelete.isChecked()
        )

    def get_checked_radiobutton(self):
        reply = None
        if self.qRadioBtnMove.isChecked():
            reply = 'move'
        if self.qRadioBtnRotate.isChecked():
            reply = 'rotate'
        if self.qRadioBtnDelete.isChecked():
            reply = 'delete'
        return reply

    @staticmethod
    def get_multi_edit_action(parent=None):
        dialog = MultiEditDialog(parent)
        result = dialog.exec_()
        return (dialog.get_checked_radiobutton(), result == PQtW.QDialog.Accepted)