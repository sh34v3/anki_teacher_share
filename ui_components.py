from aqt.qt import *
from bs4 import BeautifulSoup
from .stats_provider import DeckStatsProvider

class ClickableBarFrame(QFrame):
    """A custom QFrame that detects mouse clicks and signals which lapse bin was selected."""
    clicked = pyqtSignal(int)

    def __init__(self, lapse_value: int, parent=None) -> None:
        super().__init__(parent)
        self.lapse_value = lapse_value
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.lapse_value)
        super().mousePressEvent(event)


class DeckMetricsPanel(QWidget):
    """Main split-panel containing configurations, histogram dashboard, and explicit card table."""
    
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.current_cards = []
        self._init_ui()

    def _init_ui(self) -> None:
        # --- LEFT PANEL: Controls & Chart ---
        left_widget = QWidget(self)
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)

        self.deck_combo = QComboBox(self)
        self.deck_combo.setEditable(False)

        self.stats_container = QGroupBox("Deck Performance Metrics", self)
        stats_layout = QVBoxLayout(self.stats_container)
        
        self.total_lapses_label = QLabel("Total Lapses: 0", self)
        self.avg_time_label = QLabel("Avg Review Time: 0.0s", self)
        self.buttons_split_label = QLabel("Buttons: Again (0%) | Hard (0%) | Good (0%) | Easy (0%)", self)
        self.buttons_split_label.setWordWrap(True)
        
        stats_layout.addWidget(self.total_lapses_label)
        stats_layout.addWidget(self.avg_time_label)
        stats_layout.addWidget(self.buttons_split_label)

        self.chart_container = QWidget(self)
        self.chart_layout = QHBoxLayout(self.chart_container)
        self.chart_layout.setAlignment(Qt.AlignmentFlag.AlignBottom)
        self.chart_layout.setSpacing(12)

        left_layout.addWidget(QLabel("Select deck", self))
        left_layout.addWidget(self.deck_combo)
        left_layout.addWidget(self.stats_container)
        left_layout.addWidget(QLabel("<b>Card Distribution by Lapse Count</b><br><small>Click a bar to see specific cards</small>", self))
        left_layout.addWidget(self.chart_container, 1)

        # --- RIGHT PANEL: Card Details Table ---
        right_widget = QWidget(self)
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)

        self.table_title_label = QLabel("<b>Select a histogram column</b>", self)
        
        self.table = QTableWidget(self)
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["Card ID", "Reps", "Question"])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setWordWrap(True)

        right_layout.addWidget(self.table_title_label)
        right_layout.addWidget(self.table)

        # Splitter layout partitioning controls and detailed tables
        splitter = QSplitter(Qt.Orientation.Horizontal, self)
        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        splitter.setSizes([420, 580])

        main_layout = QVBoxLayout(self)
        main_layout.addWidget(splitter)

        # Initialize combo bindings
        from aqt import mw
        self.populate_decks()
        self.deck_combo.currentIndexChanged.connect(self.refresh)
        self.refresh()

    def populate_decks(self) -> None:
        from aqt import mw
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

        if current_text in [deck.name for deck in decks]:
            self.deck_combo.setCurrentText(current_text)
        elif decks:
            self.deck_combo.setCurrentIndex(0)
            
        self.deck_combo.blockSignals(False)

    def refresh(self) -> None:
        from aqt import mw
        self.clear_chart_layout()
        self.table.setRowCount(0)
        self.table_title_label.setText("<b>Select a histogram column</b>")
        self.current_cards = []

        if mw.col is None:
            self.reset_stats_labels()
            return

        current_name = self.deck_combo.currentText()
        if not current_name or current_name == "No collection loaded":
            self.reset_stats_labels()
            return

        selected_deck = next(
            (deck for deck in mw.col.decks.all_names_and_ids() if deck.name == current_name),
            None,
        )

        if selected_deck is None:
            self.reset_stats_labels()
            return

        # Use Stats Provider to read active card profiles
        self.current_cards = DeckStatsProvider.get_cards_for_deck(selected_deck.id)
        total_lapses = sum(card.lapses for card in self.current_cards)
        self.total_lapses_label.setText(f"Total Lapses: {total_lapses}")

        # Use Stats Provider to fetch historical telemetry metrics
        avg_time, splits = DeckStatsProvider.get_historical_metrics(selected_deck.id)
        if avg_time > 0 or any(splits.values()):
            self.avg_time_label.setText(f"Avg Review Time: {avg_time:.2f}s")
            self.buttons_split_label.setText(
                f"<b>Buttons Split:</b><br>"
                f"Again: {splits[1]:.1f}% | Hard: {splits[2]:.1f}% | "
                f"Good: {splits[3]:.1f}% | Easy: {splits[4]:.1f}%"
            )
        else:
            self.avg_time_label.setText("Avg Review Time: N/A (No history)")
            self.buttons_split_label.setText("Buttons Split: No historical review data found")

        if not self.current_cards:
            self.chart_layout.addWidget(QLabel("No card data available in this deck.", self))
            return

        # Render Histogram Graph Visual Layout Elements
        self._render_histogram()

    def _render_histogram(self) -> None:
        lapse_distribution = {}
        for card in self.current_cards:
            lapse_distribution[card.lapses] = lapse_distribution.get(card.lapses, 0) + 1

        max_lapses = max(lapse_distribution.keys())
        max_card_count = max(lapse_distribution.values())
        max_height_px = 220 

        for i in range(max_lapses + 1):
            count = lapse_distribution.get(i, 0)
            column_widget = QWidget(self)
            column_layout = QVBoxLayout(column_widget)
            column_layout.setAlignment(Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignHCenter)
            column_layout.setContentsMargins(0, 0, 0, 0)

            count_label = QLabel(str(count), self)
            count_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            column_layout.addWidget(count_label)

            bar_frame = ClickableBarFrame(i, self)
            bar_frame.setFrameShape(QFrame.Shape.StyledPanel)
            
            calculated_height = int((count / max_card_count) * max_height_px) if max_card_count > 0 else 0
            if calculated_height < 4 and count > 0: 
                calculated_height = 4
            bar_frame.setFixedSize(45, max(calculated_height, 2))
            
            bar_frame.setStyleSheet("""
                ClickableBarFrame { background-color: #2196F3; border: 1px solid #1E88E5; border-radius: 3px; }
                ClickableBarFrame:hover { background-color: #42A5F5; border: 1px solid #2196F3; }
            """)
            bar_frame.clicked.connect(self.display_cards_for_lapse)
            column_layout.addWidget(bar_frame)

            axis_label = QLabel(f"{i} Lap", self)
            axis_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            axis_label.setStyleSheet("font-size: 10px; color: gray;")
            column_layout.addWidget(axis_label)

            self.chart_layout.addWidget(column_widget)

    def display_cards_for_lapse(self, lapse_count: int) -> None:
        filtered_cards = [card for card in self.current_cards if card.lapses == lapse_count]
        self.table_title_label.setText(f"<b>Cards with exactly {lapse_count} lapse(s) ({len(filtered_cards)} cards):</b>")
        
        self.table.setRowCount(len(filtered_cards))
        for row, card in enumerate(filtered_cards):
            self.table.setItem(row, 0, QTableWidgetItem(str(card.id)))
            self.table.setItem(row, 1, QTableWidgetItem(str(card.reps)))
            
            raw_html = card.question(browser=False)
            clean_question = BeautifulSoup(raw_html, "html.parser").get_text(strip=True)
            self.table.setItem(row, 2, QTableWidgetItem(clean_question))

        self.table.resizeColumnsToContents()
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)

    def reset_stats_labels(self) -> None:
        self.total_lapses_label.setText("Total Lapses: 0")
        self.avg_time_label.setText("Avg Review Time: 0.0s")
        self.buttons_split_label.setText("Buttons: Again (0%) | Hard (0%) | Good (0%) | Easy (0%)")

    def clear_chart_layout(self) -> None:
        while self.chart_layout.count():
            item = self.chart_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()