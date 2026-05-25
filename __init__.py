# import the main window object (mw) from aqt
from aqt import mw
# import all of the Qt GUI library
from aqt.qt import *


class DeckMetricsPanel(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)

        self.deck_combo = QComboBox(self)
        self.deck_combo.setEditable(False)

        self.total_lapses_label = QLabel("Total lapses: 0", self)
        self.total_lapses_label.setWordWrap(True)

        self.table = QTableWidget(self)
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Card ID", "Lapses", "Reps", "Question"])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Select deck", self))
        layout.addWidget(self.deck_combo)
        layout.addWidget(self.total_lapses_label)
        layout.addWidget(self.table)

        self.deck_combo.currentIndexChanged.connect(self.refresh)
        self.refresh()

    def populate_decks(self) -> None:
        if mw.col is None:
            self.deck_combo.blockSignals(True)
            self.deck_combo.clear()
            self.deck_combo.addItem("No collection loaded")
            self.deck_combo.blockSignals(False)
            return

        decks = list(mw.col.decks.all_names_and_ids())
        current_text = self.deck_combo.currentText()
        self.deck_combo.blockSignals(True)
        self.deck_combo.clear()
        self.deck_combo.addItems([deck.name for deck in decks])
        self.deck_combo.blockSignals(False)

        if current_text in [deck.name for deck in decks]:
            self.deck_combo.setCurrentText(current_text)
        elif decks:
            self.deck_combo.setCurrentIndex(0)

    def refresh(self) -> None:
        self.populate_decks()

        if mw.col is None:
            self.total_lapses_label.setText("Total lapses: 0")
            self.table.setRowCount(0)
            return

        current_name = self.deck_combo.currentText()
        if not current_name:
            self.total_lapses_label.setText("Total lapses: 0")
            self.table.setRowCount(0)
            return

        selected_deck = next(
            (deck for deck in mw.col.decks.all_names_and_ids() if deck.name == current_name),
            None,
        )

        if selected_deck is None:
            self.total_lapses_label.setText("Total lapses: 0")
            self.table.setRowCount(0)
            return

        card_ids = list(mw.col.find_cards(f"did:{selected_deck.id}"))
        cards = [mw.col.get_card(card_id) for card_id in card_ids]
        cards.sort(key=lambda card: card.lapses, reverse=True)

        total_lapses = sum(card.lapses for card in cards)
        self.total_lapses_label.setText(f"Total lapses: {total_lapses}")

        top_cards = cards[:5]
        self.table.setRowCount(len(top_cards))

        for row, card in enumerate(top_cards):
            self.table.setItem(row, 0, QTableWidgetItem(str(card.id)))
            self.table.setItem(row, 1, QTableWidgetItem(str(card.lapses)))
            self.table.setItem(row, 2, QTableWidgetItem(str(card.reps)))
            self.table.setItem(row, 3, QTableWidgetItem(card.question(browser=False)))

        self.table.resizeColumnsToContents()
        self.table.horizontalHeader().setSectionResizeMode(
            3, QHeaderView.ResizeMode.Stretch
        )


class DataPanelController:
    def __init__(self) -> None:
        self.dock = None
        self.panel = None

    def show_panel(self) -> None:
        if self.dock is None:
            self.dock = QDockWidget("Teacher Share Metrics", mw)
            self.dock.setObjectName("teacher_share_metrics_panel")
            self.panel = DeckMetricsPanel(self.dock)
            self.dock.setWidget(self.panel)
            self.dock.setFeatures(
                QDockWidget.DockWidgetFeature.DockWidgetMovable
                | QDockWidget.DockWidgetFeature.DockWidgetFloatable
            )
            mw.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.dock)

        self.dock.setVisible(True)
        self.dock.raise_()
        self.panel.refresh()


controller = DataPanelController()


# KEEP, cleans up Anki menu items when reloading the addon
def addon_reloader_before():
    for action in mw.form.menuTools.actions():
        if action.text() == "Teacher Share Metrics":
            mw.form.menuTools.removeAction(action)


# create a new menu item, "Teacher Share Metrics"
action = QAction("Teacher Share Metrics", mw)
qconnect(action.triggered, controller.show_panel)
mw.form.menuTools.addAction(action)