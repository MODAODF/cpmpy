#!/usr/bin/env python

import getpass
import gettext
import json
import logging
import os
import platform

from functools import wraps
from pathlib import Path
from typing import Any

import uno
import unohelper

from com.sun.star.awt import XActionListener
from com.sun.star.awt import MessageBoxButtons
from com.sun.star.awt import XMouseListener
from com.sun.star.beans import PropertyValue
from com.sun.star.lang import XEventListener

from com.sun.star.awt.MessageBoxResults import YES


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
LANGUAGE = ''
LANG = ''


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


def init():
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
    if with_context:
        instance = _SM.createInstanceWithContext(name, _CTX)
    elif arguments:
        instance = _SM.createInstanceWithArguments(name, (arguments,))
    else:
        instance = _SM.createInstance(name)
    return instance


def mri(obj: Any) -> None:
    m = create_instance('mytools.Mri')
    if m is None:
        msg = 'Extension MRI not found'
        log.error(msg)
        return

    if hasattr(obj, 'obj'):
        obj = obj.obj
    m.inspect(obj)
    return


def get_app_config(node_name: str, key: str='', update: bool=False):
    name = 'com.sun.star.configuration.ConfigurationProvider'
    service = 'com.sun.star.configuration.ConfigurationAccess'
    if update:
        service = 'com.sun.star.configuration.ConfigurationUpdateAccess'
    cp = create_instance(name, True)
    node = PropertyValue(Name='nodepath', Value=node_name)
    try:
        ca = cp.createInstanceWithArguments(service, (node,))
        if ca and not key:
            return ca
        if ca and ca.hasByName(key):
            return ca.getPropertyValue(key)
    except Exception as e:
        error.log(e)
        return ''


def get_lang():
    global LANGUAGE, LANG

    if not LANGUAGE:
        LANGUAGE = get_app_config('org.openoffice.Setup/L10N/', 'ooLocale')
        LANG = LANGUAGE.split('-')[0]
    return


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


def question(message: str, title: str=TITLE) -> bool:
    buttons = MessageBoxButtons.BUTTONS_YES_NO
    result = msgbox(message, title, buttons, MessageBoxType.QUERYBOX)
    return result == YES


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


def set_properties(model, properties):
    if 'X' in properties:
        properties['PositionX'] = properties.pop('X')
    if 'Y' in properties:
        properties['PositionY'] = properties.pop('Y')
    keys = tuple(properties.keys())
    values = tuple(properties.values())
    model.setPropertyValues(keys, values)
    return


def get_path(name: str='UserConfig'):
    ps = _CTX.getValueByName('/singletons/com.sun.star.util.thePathSettings')
    return to_system(getattr(ps, name))


def get_path_extension(id_ext: str):
    pip = _CTX.getValueByName('/singletons/com.sun.star.deployment.PackageInformationProvider')
    return to_system(pip.getPackageLocation(id_ext))


def path_exists(path):
    return Path(path).exists()


def settings_save(prefix, data):
    FILE_NAME_SETTING = f'zaz-{prefix}.json'
    path = Path(get_path()) / FILE_NAME_SETTING
    data_json = json.dumps(data, indent=4, ensure_ascii=False, sort_keys=True)
    result = bool(Path(path).write_text(data_json, encoding='utf-8'))
    return result


def settings_read(prefix):
    FILE_NAME_SETTING = f'zaz-{prefix}.json'
    data = {}
    path = Path(get_path()) / FILE_NAME_SETTING
    if Path(path).exists():
        data = json.loads(Path(path).read_text(encoding='utf-8'))
    return data


class EventsListenerBase(unohelper.Base, XEventListener):

    def __init__(self, controller, name):
        self._controller = controller
        self._name = name

    @property
    def name(self):
        return self._name

    def disposing(self, event):
        pass


class EventsButton(EventsListenerBase, XActionListener):
    def __init__(self, controller, name):
        super().__init__(controller, name)

    def actionPerformed(self, event):
        event_name = f'{self.name}_action'
        if hasattr(self._controller, event_name):
            getattr(self._controller, event_name)(event)
        return


class EventsMouse(EventsListenerBase, XMouseListener):

    def __init__(self, controller, name):
        super().__init__(controller, name)

    def mousePressed(self, event):
        event_name = f'{self._name}_click'
        if event.ClickCount == 2:
            event_name = f'{self._name}_double_click'
        if hasattr(self._controller, event_name):
            getattr(self._controller, event_name)(event)
        return


class DialogBox():
    MODELS = {
        'label': 'com.sun.star.awt.UnoControlFixedTextModel',
        'text': 'com.sun.star.awt.UnoControlEditModel',
        'button': 'com.sun.star.awt.UnoControlButtonModel',
        'listbox': 'com.sun.star.awt.UnoControlListBoxModel',
        'line': 'com.sun.star.awt.UnoControlFixedLineModel',
    }

    def __init__(self, properties: dict={}):
        self._d = self._create(properties)
        self._events = None
        self._path_images = ''

    def _create(self, properties: dict):
        path = properties.pop('Path', '')
        if path:
            dialog = self._create_from_path(path)
        else:
            dialog = self._create_from_properties(properties)
        return dialog

    def _create_from_path(self, path: str):
        SERVICE = 'com.sun.star.awt.DialogProvider'
        dp = create_instance(SERVICE, True)
        dialog = dp.createDialog(Path(path).as_uri())
        return dialog

    def _create_from_properties(self, properties: dict):
        SERVICE_DIALOG = 'com.sun.star.awt.UnoControlDialog'
        dialog = create_instance(SERVICE_DIALOG, True)
        model = create_instance(f'{SERVICE_DIALOG}Model', True)

        properties['Width'] = properties.get('Width', 200)
        properties['Height'] = properties.get('Height', 150)

        set_properties(model, properties)
        dialog.setModel(model)
        dialog.setVisible(False)
        toolkit = create_instance('com.sun.star.awt.Toolkit', True)
        dialog.createPeer(toolkit, None)
        return dialog

    def _connect_listeners(self):
        for control in self._d.Controls:
            self._add_listeners(control)
        return

    def _add_listeners(self, control):
        name = control.Model.Name
        listeners = {
            'addActionListener': EventsButton,
            'addMouseListener': EventsMouse,
        }
        # ~ log.debug(control.ImplementationName)
        for method, custom_events in listeners.items():
            if hasattr(control, method):
                getattr(control, method)(custom_events(self.events, name))
        return

    @property
    def events(self):
        return self._events
    @events.setter
    def events(self, controllers):
        self._events = controllers(self)
        self._connect_listeners()

    @property
    def path_images(self):
        return self._path_images
    @path_images.setter
    def path_images(self, value):
        self._path_images = value

    def _set_image_url(self, image: str):
        if Path(image).exists():
            path_image = Path(image).as_uri()
        else:
            path_image = f'{self.path_images}/{image}'
        return get_graphic(path_image)

    def _special_properties(self, tipo, properties):
        if tipo == 'button':
            properties['ImagePosition'] = properties.get('ImagePosition', 1)
            properties['FocusOnClick'] = properties.get('FocusOnClick', False)
            if 'ImageURL' in properties:
                #  properties['ImageURL'] = self._set_image_url(properties['ImageURL'])
                properties['Graphic'] = self._set_image_url(properties['ImageURL'])
            return properties

        return properties

    def add_control(self, properties):
        tipo = properties.pop('Type').lower()
        model = self._d.Model.createInstance(self.MODELS[tipo])
        properties = self._special_properties(tipo, properties)
        set_properties(model, properties)
        name = properties['Name']
        self._d.Model.insertByName(name, model)
        control = self._d.getControl(name)
        if self._events:
            self._add_listeners(control)
        setattr(self, name, control)
        return control

    def remove_control(self, name):
        self._d.Model.removeByName(name)
        return

    def open(self):
        return self._d.execute()

    def close(self):
        return self._d.endDialog(0)

    def move(self, control, base, x=0, y=5):
        if x:
            x = base.Model.PositionX + base.Model.Width + x
        else:
            x = base.Model.PositionX

        if y:
            y = base.Model.PositionY + base.Model.Height + y
        else:
            y = base.Model.PositionY

        control.Model.PositionX = x
        control.Model.PositionY = y
        return


def create_dialog_box(properties: dict={}):
    return DialogBox(properties)


def install_locales(path: str, domain: str='base', dir_locales='locales'):
    get_lang()
    path_locales = Path(path) / dir_locales
    try:
        lang = gettext.translation(domain, path_locales)
        lang.install()
        _ = lang.gettext
    except Exception as e:
        from gettext import gettext as _
        log.error(e)
    return _


def get_graphic(path_image):
    args = dict_to_property({'URL': Path(path_image).as_uri()})
    gp = create_instance('com.sun.star.graphic.GraphicProvider')
    graphic = gp.queryGraphic(args)
    return graphic

#  def layout_manager(doc):
    #  lm = LOLayoutManager(doc.CurrentController.Frame)
    #  return lm
