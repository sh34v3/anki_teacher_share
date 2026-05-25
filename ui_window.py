from aqt import mw
from aqt.qt import *
from .ui_components import DeckMetricsPanel

class DataPanelWindow(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Teacher Share Metrics")
        self.setMinimumSize(950, 550)

        self.panel = DeckMetricsPanel(self)
        layout = QVBoxLayout(self)
        layout.addWidget(self.panel)
        self.resize(1100, 650)

    def refresh(self) -> None:
        self.panel.populate_decks()
        self.panel.refresh()


class DataPanelController:
    def __init__(self) -> None:
        self.window = None

    def show_panel(self) -> None:
        if self.window is None:
            self.window = DataPanelWindow(mw)

        self.window.show()
        self.window.raise_()
        self.window.activateWindow()
        self.window.refresh()
    