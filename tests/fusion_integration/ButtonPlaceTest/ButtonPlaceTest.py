# ABOUTME: In-Fusion check that a button shows in one panel only: the add-in's code places a test button in the usual
# ABOUTME: panel, then in a custom one, beside a running copy of the add-in, and the check logs PASS/FAIL lines.
import importlib.util
import os
import sys
import time
import traceback
from xml.etree import ElementTree

import adsk
import adsk.core

TAG = 'ButtonPlaceTest'
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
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


def load_addin(app):
    """Imports the add-in's main file under a name of its own. The add-in puts its folder on sys.path, which must not
    stay there for a running copy."""
    path = list(sys.path)
    spec = importlib.util.spec_from_file_location(
        'documentationtoolkit_under_test', os.path.join(REPO_ROOT, 'erikbuild-FusionDocumentationToolkit.py'))
    addin = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(addin)
    finally:
        sys.path[:] = path
    addin._ui = app.userInterface
    return addin


def solid_tab_panels(app):
    """The panels on the design workspace's Solid tab."""
    workspace = app.userInterface.workspaces.itemById('FusionSolidEnvironment')
    return workspace.toolbarTabs.itemById('SolidTab').toolbarPanels


def panels_remembering_pin(app):
    """The panels on the Solid tab in which Fusion remembers the button as pinned. It shows the button in all of them
    from its next start on. The API reports only the panels that hold it."""
    end = time.monotonic() + 1  # Fusion takes note of a pin within a fifth of a second of processing events.
    while time.monotonic() < end:
        adsk.doEvents()
    text = app.executeTextCommand('Options.Get ToolbarCustomizationXMLString')
    toolbars = ElementTree.fromstring(text[text.index('<ToolbarCustomization>'):])
    pins = {panel.get('Id'): panel.get('Value').split(';')
            for panel in toolbars.iterfind('Toolbar[@Id="FusionAssetType"]/Panel')}
    return [panel.id for panel in solid_tab_panels(app) if BUTTON_ID in pins.get(panel.id, [])]


def check_where_the_button_goes(app, addin, panel, case):
    """Places the button as the add-in does when it starts, and removes it as it does when it stops."""
    addin.register_command(panel, BUTTON_ID, TAG, '', os.path.join(REPO_ROOT, 'resources', 'capture'),
                           addin.CommandCreatedHandler())
    pinned = [found.id for found in solid_tab_panels(app) if found.promotedControls.itemById(BUTTON_ID)]
    remembered = panels_remembering_pin(app)
    addin.purge_stale_controls((BUTTON_ID,))
    app.userInterface.commandDefinitions.itemById(BUTTON_ID).deleteMe()
    check(pinned == [panel.id], '{}, the button is pinned on the Solid tab in {} (expected {})'.format(
        case, pinned, panel.id))
    check(remembered == [panel.id], '{}, Fusion remembers the pin in {} (expected {})'.format(
        case, remembered, panel.id))


def run(context):
    app = adsk.core.Application.get()
    try:
        addin = load_addin(app)
        usual_panel = app.userInterface.allToolbarPanels.itemById(addin.PANEL_ID)
        check_where_the_button_goes(app, addin, usual_panel, 'with use_custom_panel off')
        own_panel = addin.get_or_create_custom_panel(OWN_PANEL, 'TEST')
        check_where_the_button_goes(app, addin, own_panel, 'with use_custom_panel on')
        own_panel.deleteMe()
    except Exception:
        check(False, 'test run raised:\n{}'.format(traceback.format_exc()))
    report(app)
