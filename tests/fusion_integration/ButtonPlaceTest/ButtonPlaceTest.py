# ABOUTME: In-Fusion check that a button shows in one panel only, and stays unpinned once someone unpins it: a copy of
# ABOUTME: the add-in places and removes a test button beside a running copy, and the check logs PASS/FAIL lines.
import contextlib
import importlib.util
import os
import shutil
import sys
import tempfile
import time
import traceback
from xml.etree import ElementTree

import adsk
import adsk.core

TAG = 'ButtonPlaceTest'
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
ADDIN_FILE = 'erikbuild-FusionDocumentationToolkit.py'
BUTTON_ID = TAG + '_button'
OWN_PANEL = TAG + '_panel'

_results = []


def check(condition, label):
    _results.append((bool(condition), label))


def report(app):
    failures = [label for ok, label in _results if not ok]
    for ok, label in _results:
        app.log('[{}] {} {}'.format(TAG, 'PASS' if ok else 'FAIL', label))
    app.log('[{}] ==== {} passed, {} failed ===='.format(TAG, len(_results) - len(failures), len(failures)))
    _results.clear()


def copy_of_addin(folder):
    """The add-in's code in folder. A copy keeps there which buttons are unpinned."""
    for name in (ADDIN_FILE, 'explode.py'):
        shutil.copy(os.path.join(REPO_ROOT, name), folder)
    return folder


def load_addin(app, folder):
    """Imports the add-in in folder fresh, with command ids that a running copy doesn't use. The add-in puts its folder
    on sys.path and imports explode from there. Neither must stay for a running copy."""
    path, explode = list(sys.path), sys.modules.pop('explode', None)
    spec = importlib.util.spec_from_file_location('documentationtoolkit_under_test', os.path.join(folder, ADDIN_FILE))
    addin = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(addin)
    finally:
        sys.path[:] = path
        del sys.modules['explode']
        if explode:
            sys.modules['explode'] = explode
    addin._ui = app.userInterface
    addin.CMD_ID = BUTTON_ID
    addin.CAPTURE_CMD_ID, addin.CONFIGURE_CAPTURE_CMD_ID = BUTTON_ID + '_capture', BUTTON_ID + '_configure'
    addin.explode.EXPLODE_CMD_ID, addin.explode.RESTORE_CMD_ID = BUTTON_ID + '_explode', BUTTON_ID + '_restore'
    addin.explode.FLIP_CMD_ID = BUTTON_ID + '_flip'
    return addin


def place_button(addin, panel):
    """Places the button as the add-in does when it starts."""
    addin._active_panel_id = panel.id
    addin.register_command(panel, BUTTON_ID, TAG, '', os.path.join(REPO_ROOT, 'resources', 'capture'),
                           addin.CommandCreatedHandler())


def solid_tab_panels(app):
    """The panels on the design workspace's Solid tab. The tab's own list can't be walked: it can keep an invalid slot
    after a panel was removed."""
    workspace = app.userInterface.workspaces.itemById('FusionSolidEnvironment')
    on_tab = workspace.toolbarTabs.itemById('SolidTab').toolbarPanels
    return [panel for panel in workspace.toolbarPanels if on_tab.itemById(panel.id)]


def let_fusion_take_note():
    """Processes events for a second. Fusion takes note of a changed pin within a fifth of a second."""
    end = time.monotonic() + 1
    while time.monotonic() < end:
        adsk.doEvents()


def panels_remembering_pin(app):
    """The panels on the Solid tab in which Fusion remembers the button as pinned. It shows the button in all of them
    from its next start on. The API reports only the panels that hold it."""
    let_fusion_take_note()
    text = app.executeTextCommand('Options.Get ToolbarCustomizationXMLString')
    toolbars = ElementTree.fromstring(text[text.index('<ToolbarCustomization>'):])
    pins = {panel.get('Id'): panel.get('Value').split(';')
            for panel in toolbars.iterfind('Toolbar[@Id="FusionAssetType"]/Panel')}
    return [panel.id for panel in solid_tab_panels(app) if BUTTON_ID in pins.get(panel.id, [])]


def check_where_the_button_goes(app, addin, panel, case):
    place_button(addin, panel)
    pinned = [found.id for found in solid_tab_panels(app) if found.promotedControls.itemById(BUTTON_ID)]
    remembered = panels_remembering_pin(app)
    addin.stop({})
    check(pinned == [panel.id], '{}, the button is pinned on the Solid tab in {} (expected {})'.format(
        case, pinned, panel.id))
    check(remembered == [panel.id], '{}, Fusion remembers the pin in {} (expected {})'.format(
        case, remembered, panel.id))


@contextlib.contextmanager
def panel_with_another_button(app):
    """The test's own panel, with another pinned button in it. Fusion always keeps one button pinned in a panel, so the
    test button can only be unpinned beside another one."""
    ui = app.userInterface
    definition = ui.commandDefinitions.addButtonDefinition(OWN_PANEL + '_neighbor', 'Neighbor', '')
    tab = ui.workspaces.itemById('FusionSolidEnvironment').toolbarTabs.itemById('SolidTab')
    panel = tab.toolbarPanels.add(OWN_PANEL, 'TEST')
    neighbor = panel.controls.addCommand(definition)
    neighbor.isPromoted = True
    try:
        yield panel
    finally:
        neighbor.isPromoted = False  # It has no icon, so Fusion lets it be and forgets the panel's pins.
        let_fusion_take_note()
        neighbor.deleteMe()
        panel.deleteMe()
        definition.deleteMe()


def check_pin_is_kept(app, folder):
    """Unpins the button as someone does by hand in the toolbar, pins it again, and looks for it after the next start
    each time."""
    with panel_with_another_button(app) as panel:
        for pinned in (False, True, False):
            addin = load_addin(app, folder)
            place_button(addin, panel)
            panel.controls.itemById(BUTTON_ID).isPromoted = pinned
            addin.stop({})
            addin = load_addin(app, folder)
            place_button(addin, panel)
            remembered = panels_remembering_pin(app)
            placed = panel.controls.itemById(BUTTON_ID) is not None
            addin.stop({})
            check(placed and remembered == ([OWN_PANEL] if pinned else []),
                  '{} by hand, the button is in its panel ({}) and pinned in {} after the next start'.format(
                      'pinned' if pinned else 'unpinned', placed, remembered))


def run(context):
    app = adsk.core.Application.get()
    try:
        with tempfile.TemporaryDirectory() as folder:
            addin = load_addin(app, copy_of_addin(folder))
            usual_panel = app.userInterface.allToolbarPanels.itemById(addin.PANEL_ID)
            check_where_the_button_goes(app, addin, usual_panel, 'with use_custom_panel off')
            own_panel = addin.get_or_create_custom_panel(OWN_PANEL, 'TEST')
            check_where_the_button_goes(app, addin, own_panel, 'with use_custom_panel on')
            own_panel.deleteMe()
            check_pin_is_kept(app, folder)
    except Exception:
        check(False, 'test run raised:\n{}'.format(traceback.format_exc()))
    report(app)
