#!/usr/bin/env python

import getpass
import logging
import os
import platform

from functools import wraps
from typing import Any

import uno

from com.sun.star.awt import MessageBoxButtons
from com.sun.star.beans import PropertyValue


_CTX = None
_SM = None
_DESKTOP = None


# Global variables
OS = platform.system()
DESKTOP = os.environ.get('DESKTOP_SESSION', '')
PC = platform.node()
USER = getpass.getuser()
IS_WIN = OS == 'Windows'
IS_MAC = OS == 'Darwin'
IS_FLATPAK = bool(os.getenv("FLATPAK_ID", ""))
IS_APPIMAGE = bool(os.getenv("APPIMAGE", ""))
TITLE = 'LibreOffice'


_LOG_FORMAT = '%(asctime)s - %(levelname)s - %(message)s'
_LOG_DATE = '%Y/%m/%d %H:%M:%S'
if IS_WIN:
    logging.addLevelName(logging.ERROR, 'ERROR')
    logging.addLevelName(logging.DEBUG, 'DEBUG')
    logging.addLevelName(logging.INFO, 'INFO')
else:
    logging.addLevelName(logging.ERROR, '\033[1;41mERROR\033[1;0m')
    logging.addLevelName(logging.DEBUG, '\x1b[33mDEBUG\033[1;0m')
    logging.addLevelName(logging.INFO, '\x1b[32mINFO\033[1;0m')
logging.basicConfig(level=logging.DEBUG, format=_LOG_FORMAT, datefmt=_LOG_DATE)
log = logging.getLogger(__name__)


class MessageBoxType():
    from com.sun.star.awt.MessageBoxType \
        import MESSAGEBOX, INFOBOX, WARNINGBOX, ERRORBOX, QUERYBOX


def _init():
    global _CTX, _SM

    _CTX = uno.getComponentContext()
    _SM = _CTX.getServiceManager()
    return


def catch_exception(f: Any):
    @wraps(f)
    def func(*args, **kwargs):
        try:
            return f(*args, **kwargs)
        except Exception as e:
            name = f.__name__
            log.error(name, exc_info=True)
    return func


def create_instance(name: str, with_context: bool=False, arguments: Any=None) -> Any:
    if _CTX is None:
        _init()

    if with_context:
        instance = _SM.createInstanceWithContext(name, _CTX)
    elif arguments:
        instance = _SM.createInstanceWithArguments(name, (arguments,))
    else:
        instance = _SM.createInstance(name)
    return instance


def dict_to_property(values: dict, uno_any: bool=False):
    ps = tuple([PropertyValue(Name=n, Value=v) for n, v in values.items()])
    if uno_any:
        ps = uno.Any('[]com.sun.star.beans.PropertyValue', ps)
    return ps


def to_system(path):
    return uno.fileUrlToSystemPath(path)


def msgbox(message: Any, title: str=TITLE, \
    buttons=MessageBoxButtons.BUTTONS_OK, \
    type_message_box=MessageBoxType.INFOBOX) -> int:

    toolkit = create_instance('com.sun.star.awt.Toolkit')
    parent = toolkit.getDesktopWindow()
    box = toolkit.createMessageBox(parent, type_message_box, buttons, title, str(message))
    return box.execute()


def execute_dispatch(doc: Any, command: str, args: dict={}) -> None:
    dispatch = create_instance('com.sun.star.frame.DispatchHelper')
    frame = doc.CurrentController.Frame
    url = command
    if not command.startswith('.uno:'):
        url = f'.uno:{command}'
    opt = dict_to_property(args)
    dispatch.executeDispatch(frame, url, '', 0, opt)
    return


def get_type(doc):
    MODULES = {
        'com.sun.star.frame.StartModule': 'main',
        'com.sun.star.sheet.SpreadsheetDocument': 'calc',
        'com.sun.star.text.TextDocument': 'writer',
        'com.sun.star.drawing.DrawingDocument': 'draw',
        'com.sun.star.presentation.PresentationDocument': 'impress',
        'com.sun.star.formula.FormulaProperties': 'math',
        'com.sun.star.sdb.OfficeDatabaseDocument': 'base',
        'com.sun.star.script.BasicIDE': 'basicide',
    }
    mm = create_instance('com.sun.star.frame.ModuleManager')
    type_module = mm.identify(doc)
    return MODULES[type_module]


def _active():
    global _DESKTOP
    if _DESKTOP is None:
        _DESKTOP = create_instance('com.sun.star.frame.Desktop', True)
    return _DESKTOP.getCurrentComponent()


def _current_selection():
    doc = _active()
    return doc.CurrentSelection


def __getattr__(name):
    result = None
    g = globals()
    if f'_{name}' in g:
        result = g[f'_{name}']()
    else:
        raise AttributeError(f"module '{__name__}' has no attribute '{name}'")
    return result


def current_region(cell):
    cursor = cell.Spreadsheet.createCursorByRange(celda)
    cursor.collapseToCurrentRegion()
    rango = cell.Spreadsheet[cursor.AbsoluteName]
    return rango
