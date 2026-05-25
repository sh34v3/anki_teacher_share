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