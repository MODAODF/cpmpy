#!/usr/bin/env python

import uno
import unohelper

from com.sun.star.awt import XActionListener
from com.sun.star.awt import Rectangle
from com.sun.star.awt import WindowDescriptor
from com.sun.star.beans import PropertyValue
from com.sun.star.frame import XToolbarController
from com.sun.star.lang import XInitialization
from com.sun.star.lang import XEventListener
from com.sun.star.util import XUpdatable
from com.sun.star.frame import XStatusListener


EVENTS = None
OPTIONS = {}


_CTX = uno.getComponentContext()
_SM = _CTX.getServiceManager()


def dict_to_property(values: dict, uno_any: bool=False):
    ps = tuple([PropertyValue(Name=n, Value=v) for n, v in values.items()])
    if uno_any:
        ps = uno.Any('[]com.sun.star.beans.PropertyValue', ps)
    return ps


class WindowAttribute():
    from com.sun.star.awt.WindowAttribute import SHOW


class WindowClass():
    from com.sun.star.awt.WindowClass import SIMPLE


class EventsListenerBase(unohelper.Base, XEventListener):

    def __init__(self, controller, name):
        self._controller = controller
        self._name = name

    @property
    def name(self):
        return self._name

    def disposing(self, event):
        self._controller = None


class EventsButton(EventsListenerBase, XActionListener):

    def __init__(self, controller, name):
        super().__init__(controller, name)

    def actionPerformed(self, event):
        event_name = 'button_action'
        #  if hasattr(self._controller, event_name):
        getattr(self._controller, event_name)(event, self.name)
        return


class ToolBarItem(unohelper.Base, XInitialization, XUpdatable, XToolbarController, XStatusListener):
    #  https://api.libreoffice.org/docs/idl/ref/structcom_1_1sun_1_1star_1_1awt_1_1WindowDescriptor.html#abbe7984adc1b7d664ea00fefb8a006b0
    ATTRIBUTES = {
        'pushbutton': WindowAttribute.SHOW,
    }

    def __init__(self, ctx, module, frame, sm, parent, identifier, cmd_url, p):
        data = cmd_url.Value.split('.')
        self.name = data[-1].lower()
        self.type = data[-2].lower()

    def initialize(self, args):
        pass

    def update(self):
        pass

    def statusChanged(self, state):
        pass

    def execute(self, KeyModifier):
        pass

    def click(self):
        pass

    def doubleClick(self):
        pass

    def createPopupWindow(self):
        return

    def _make_window(self, parent, args):
        toolkit = _SM.createInstanceWithContext('com.sun.star.awt.Toolkit', _CTX)

        wd = WindowDescriptor()
        wd.Type = WindowClass.SIMPLE
        wd.Parent = parent
        wd.Bounds = Rectangle(0, 0, args.get('Width', 25), args.get('Height', 25))
        wd.ParentIndex = -1
        wd.WindowAttributes = self.ATTRIBUTES[self.type]
        wd.WindowServiceName = self.type

        return toolkit.createWindow(wd)

    def _setting_pushbutton(self, win, args):
        win.Label = args['Label']
        win.addActionListener(EventsButton(EVENTS, args['Name']))
        return

    def createItemWindow(self, parent):
        args = OPTIONS[self.name]
        control = self._make_window(parent, args)
        getattr(self, f'_setting_{self.type}')(control, args)
        return control


class BaseObject():

    def __init__(self, obj):
        self._obj = obj

    def __enter__(self):
        return self

    @property
    def obj(self):
        return self._obj


class LOLayoutManager(BaseObject):
    PR = 'private:resource'
    TB = 'toolbar'
    MB = 'menubar'
    SB = 'statusbar'

    def __init__(self, obj):
        super().__init__(obj.LayoutManager)
        self._frame = obj

    def __getitem__(self, index):
        """ """
        url = self._get_url(index)
        return self.obj.getElement(url)

    @property
    def visible(self):
        """ """
        return self.obj.isVisible()
    @visible.setter
    def visible(self, value):
        self.obj.Visible = value

    @property
    def elements(self):
        """ """
        return [e.ResourceURL[17:] for e in self.obj.Elements]

    def _get_url(self, url):
        if url.startswith(self.MB) or url.startswith(self.SB):
            url = f'{self.PR}/{url}'
        elif not url.startswith(self.TB):
            url = f'{self.PR}/{self.TB}/{url}'
        #  print('URL', url)
        return url

    def show(self, name):
        self.obj.showElement(self._get_url(name))
        return

    def hide(self, name):
        self.obj.hideElement(self._get_url(name))
        return

    def _create_service(self, name, item):
        global OPTIONS
        OPTIONS[item['Name'].lower()] = item

        service = f"{name}.ToolBar.{item['Type']}.{item['Name']}"
        service_impl = f'{service}.Impl'
        ssf = unohelper.createSingleServiceFactory(ToolBarItem, service_impl, (service,))
        if service in _SM.AvailableServiceNames:
            _SM.remove(service_impl)
        _SM.insert(ssf)
        return

    def _insert_items(self, name, items):
        tcf = _SM.createInstanceWithContext("com.sun.star.frame.ToolbarControllerFactory", _CTX)
        toolbar = self[name]
        settings = toolbar.getSettings(True)

        for item in items:
            service = f"{name}.ToolBar.{item['Type']}.{item['Name']}"
            cmd_url = f".uno:{service}"
            #  print(cmd_url)
            if tcf.hasController(cmd_url, ''):
                tcf.deregisterController(cmd_url, '')
            tcf.registerController(cmd_url, '', service)

            data = {'CommandURL': cmd_url, 'Label': item['Label']}
            properties = dict_to_property(data, True)
            uno.invoke(settings, 'insertByIndex', (settings.Count, properties))

        toolbar.setSettings(settings)

        return

    #  https://forum.openoffice.org//en/forum/viewtopic.php?t=108410
    def create(self, name: str, options: tuple, events):
        global EVENTS
        EVENTS = events()

        self.destroy(name)
        url = self._get_url(name)
        self.obj.createElement(url)
        new = self.obj.getElement(url)
        settings = new.getSettings(True)
        settings.UIName = name
        new.Settings = settings

        for item in options:
            self._create_service(name, item)

        self._insert_items(name, options)

        return

    def destroy(self, name):
        self.obj.destroyElement(self._get_url(name))
        return

    def dock(self, url):
        url = self._get_url(url)
        return
