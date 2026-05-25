# -*- coding: utf-8 -*-
# Copyright (C) 2026 Jason Karos
# License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html

"""
Anki add-on that allows teachers to view performance metrics for shared decks.

Modules:
 - __init__.py:        Initializes the add-on, sets up the menu action to open the 
                       metrics panel, handles recursive reloading logic, and defines 
                       the `addon_reloader_before` function for cleanup during reloads.
 - stats_provider.py:  Contains the `DeckStatsProvider` class, responsible for querying 
                       Anki's collection and review logs database to calculate deck 
                       metrics (such as average review times and button split percentages).
 - ui_window.py:       Defines the `DataPanelWindow` class, a QDialog that serves as the main window for the addon.
 - ui_components.py:   Contains the `DeckMetricsPanel` class, a custom QWidget that 
                       displays deck performance metrics (such as card lapse breakdowns 
                       and repetition history) inside a structured QTableWidget layout.
"""

from aqt import mw
from aqt.qt import *

from .ui_window import DataPanelController

controller = DataPanelController()

def addon_reloader_before():
    """Cleanup target components gracefully prior to processing an Anki Addon reloader sweep."""
    for action in mw.form.menuTools.actions():
        if action.text() == "Teacher Share Metrics":
            mw.form.menuTools.removeAction(action)

# Build custom action hook bindings inside Tools drop menus
action = QAction("Teacher Share Metrics", mw)
qconnect(action.triggered, controller.show_panel)
mw.form.menuTools.addAction(action)