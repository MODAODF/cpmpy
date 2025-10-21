import math

import uno
import unohelper
from com.sun.star.task import XJobExecutor

import easymacromin as app


_ = None
ID_EXTENSION = 'org.cpmpy.zaz'
SERVICE = ('com.sun.star.task.Job',)

SYMBOLS = {
    'comma': '，',
    'period': '。',
    'dot': '、',
    'semicolon': '；',
    'colon': '：',
    'exclamation': '！',
    'question': '？',
    'brackets1': '（）',
    'brackets2': '〔〕',
    'brackets3': '【】',
    'chineseqm1': '「」',
    'chineseqm2': '『』',
    'booknqm1': '〈〉',
    'booknqm2': '《》',
    'quotationm1': '‘’',
    'quotationm2': '“”',
    'ellipsis1': '…',
    'ellipsis2': '‥',
    'ellipsis3': '‧',
    'dash': '—',
    'underscore': '＿',
    'slash': '∕',
    'reference': '※',
    'yen': '￥',
    'square': '□',
    'squaref': '■',
    'circle': '○',
    'circlef': '●',
    'checkedbox': '☑',
    'xbox': '☒',
    'checked': '✔',
    'xmark': '✕',
    'plus': '＋',
    'minus': '－',
    'multiply': '×',
    'obelus': '÷',
    'arrowr': '→',
    'arrowl': '←',
    'arrowup': '↑',
    'arrowd': '↓',
    'degreec': '℃',
    'degreef': '℉',
}

SYMBOLS2 = ('brackets1', 'brackets2', 'brackets3', 'chineseqm1', 'chineseqm2', 'booknqm1',
    'booknqm2', 'quotationm1', 'quotationm2')

UNOBJECTS = (
    'com.sun.star.drawing.svxshapecollection',
    'sccellrangeobj',
    'sccellobj',
    )

MOVECURSOR = (
    'swxtextranges',
    )

CUSTOM = []

gainsboro = 14474460


class EventsLabel():
    COLOR = 15794160

    def __init__(self, dialog):
        self.d = dialog

    def label_click(self, event):
        for i in range(len(CUSTOM)):
            label_name = f'lbl_symbol_{i}'
            label = getattr(self.d, label_name)
            label.Model.BackgroundColor = gainsboro

        event.Source.Model.BackgroundColor = self.COLOR
        setattr(self.d, 'last_label', event.Source.Model)
        return

    def label_double_click(self, event):
        doc = app.active
        symbol = event.Source.Model.Label
        try:
            opt = {'Symbols': symbol}
            app.execute_dispatch(doc, 'InsertSymbol', opt)
        except Exception as e:
            app.log.error(e)
        #self.d.close()
        return


def _add_symbol(dialog, symbol, name):
    global CUSTOM

    x = 5
    y = 95
    w = 20
    h = 20
    step = 10
    count = len(CUSTOM)
    res = count % step
    floor = math.floor(count / step)
    if res:
        x += w * res
    if floor:
        y += h * floor

    CUSTOM.append((symbol, name))

    properties = {
        'Type': 'Label',
        'Name': f'lbl_symbol_{count}',
        'Label': symbol,
        'VerticalAlign': 1,
        'Align': 1,
        'Width': 15,
        'Height': 15,
        'Border': 1,
        'X': x,
        'Y': y,
        'Tag': str(count),
        'HelpText': name,
        'BackgroundColor': gainsboro,
        'FontWeight': 150,
    }
    label = dialog.add_control(properties)
    label.addMouseListener(app.EventsMouse(EventsLabel(dialog), 'label'))

    return


class Events():

    def __init__(self, dialog):
        self.d = dialog
        self.d.last_label = None

    @app.catch_exception
    def cmd_add_click(self, event):
        symbol = self.d.txt_new_symbol.Model.Text.strip()
        name = self.d.txt_new_name.Model.Text.strip()

        if not symbol:
            msg = _('The new symbol is required')
            app.msgbox(msg)
            return

        if len(symbol) > 2:
            msg = _('The maximum length is two')
            app.msgbox(msg)
            return

        if not name:
            msg = _('The name of symbol is required')
            app.msgbox(msg)
            return

        _add_symbol(self.d, symbol, name)

        self.d.txt_new_symbol.Model.Text = ''
        self.d.txt_new_name.Model.Text = ''

        return

    def cmd_save_click(self, event):
        app.settings_save(ID_EXTENSION, {'symbols': CUSTOM})
        self.d.close()
        return

    def _remove_symbol(self):
        global CUSTOM

        count = len(CUSTOM) - 1
        index = int(self.d.last_label.Tag)
        CUSTOM.pop(index)

        self.d.last_label.BackgroundColor = gainsboro
        self.d.remove_control(f'lbl_symbol_{count}')

        i = index
        for symbol, name in CUSTOM[index:]:
            label_name = f'lbl_symbol_{i}'
            label = getattr(self.d, label_name)
            label.Model.Tag = i
            label.Model.Label = symbol
            label.Model.HelpText = name
            i += 1

        self.d.last_label = None

        return

    def cmd_delete_click(self, event):
        if self.d.last_label is None:
            msg = _('Select the symbol to be deleted')
            app.msgbox(msg)
            return

        msg = _('Are you sure you want to delete the selected symbol?')
        if app.question(msg):
            self._remove_symbol()
        return


class CpmPY(unohelper.Base, XJobExecutor):

    def __init__(self, ctx):
        self.ctx = ctx
        app.init()

    def _set_custom_symbols(self, dialog):
        symbols = app.settings_read(ID_EXTENSION).get('symbols', [])

        for s, n in symbols:
            _add_symbol(dialog, s, n)

        return

    @app.catch_exception
    def _custom_symbols(self):
        global _, CUSTOM

        path_extension = app.get_path_extension(ID_EXTENSION)
        path_images = f'{path_extension}/images'
        _ = app.install_locales(path_extension, 'cpmpy', 'locales')

        properties = {
            'Title': _('Custom Symbols'),
            'Width': 205,
            'Height': 220,
        }
        dialog = app.create_dialog_box(properties)
        dialog.events = Events
        dialog.path_images = path_images

        properties = {
            'Type': 'Label',
            'Name': 'lbl_new_symbol',
            'Label': _('New symbol: '),
            'VerticalAlign': 1,
            'Align': 0,
            'Width': 40,
            'Height': 15,
            'X': 5,
            'Y': 5,
            'Border': 1,
        }
        lbl_new_symbol = dialog.add_control(properties)

        properties = {
            'Type': 'Text',
            'Name': 'txt_new_symbol',
            'Width': 20,
            'Height': 15,
        }
        txt_new_symbol = dialog.add_control(properties)

        properties = {
            'Type': 'Label',
            'Name': 'lbl_new_name',
            'Label': _('Name: '),
            'VerticalAlign': 1,
            'Align': 0,
            'Width': 25,
            'Height': 15,
            'Border': 1,
        }
        lbl_new_name = dialog.add_control(properties)

        properties = {
            'Type': 'Text',
            'Name': 'txt_new_name',
            'Width': 65,
            'Height': 15,
        }
        txt_new_name = dialog.add_control(properties)

        properties = {
            'Type': 'Button',
            'Name': 'cmd_add',
            'Width': 15,
            'Height': 15,
            'ImageURL': 'add-symbol.svg',
        }
        cmd_add = dialog.add_control(properties)

        properties = {
            'Type': 'Line',
            'Name': 'line_1',
            'Width': 195,
            'Height': 10,
        }
        line_1 = dialog.add_control(properties)

        properties = {
            'Type': 'Line',
            'Name': 'line_2',
            'Width': 195,
            'Height': 10,
        }
        line_2 = dialog.add_control(properties)

        properties = {
            'Type': 'Button',
            'Name': 'cmd_save',
            'Label': _('Save'),
            'Width': 50,
            'Height': 15,
            'ImageURL': 'save.svg',
            'X': 78,
            'Y': 185,
        }
        cmd_save = dialog.add_control(properties)

        properties = {
            'Type': 'Button',
            'Name': 'cmd_delete',
            'Label': '',
            'Width': 15,
            'Height': 15,
            'ImageURL': 'delete.svg',
            'X': 185,
            'Y': 160,
        }
        dialog.add_control(properties)

        properties = {
            'Type': 'Label',
            'Name': 'lbl_instru1',
            'Label': _('Double-click a symbol to insert into the document.'),
            'VerticalAlign': 1,
            'Align': 0,
            'Width': 180,
            'Height': 15,
            'Border': 0,
        }
        lbl_instru1 = dialog.add_control(properties)

        properties = {
            'Type': 'Label',
            'Name': 'lbl_instru2',
            'Label': _('Click a symbol then click Delete to delete a symbol.'),
            'VerticalAlign': 1,
            'Align': 0,
            'Width': 180,
            'Height': 15,
            'Border': 0,
        }
        lbl_instru2 = dialog.add_control(properties)

        properties = {
            'Type': 'Label',
            'Name': 'lbl_instru3',
            'Label': _('Remember to save after adding or deleting symbols.'),
            'VerticalAlign': 1,
            'Align': 0,
            'Width': 180,
            'Height': 15,
            'Border': 0,
        }
        lbl_instru3 = dialog.add_control(properties)

        dialog.move(txt_new_symbol, lbl_new_symbol, x=5, y=0)
        dialog.move(lbl_new_name, txt_new_symbol, x=10, y=0)
        dialog.move(txt_new_name, lbl_new_name, x=5, y=0)
        dialog.move(cmd_add, txt_new_name, x=10, y=0)
        dialog.move(lbl_instru1, lbl_new_symbol)
        dialog.move(lbl_instru2, lbl_instru1)
        dialog.move(lbl_instru3, lbl_instru2)
        dialog.move(line_1, lbl_instru3)
        dialog.move(line_2, line_1, x=0, y=80)

        self._set_custom_symbols(dialog)

        dialog.open()
        CUSTOM = []

        return

    def trigger(self, args):
        if args == 'addsymbol':
            self._custom_symbols()
            return

        doc = app.active
        selection = app.current_selection
        name = selection.ImplementationName.lower()

        try:
            #  app.log.debug(name)
            opt = {'Symbols': SYMBOLS[args]}
            app.execute_dispatch(doc, 'InsertSymbol', opt)
            if args in SYMBOLS2 and name in MOVECURSOR:
                app.execute_dispatch(doc, 'GoLeft')
        except Exception as e:
            msg = f'UNO: {name}'
            app.log.error(msg)
            app.log.error(e)

        return


g_ImplementationHelper = unohelper.ImplementationHelper()
g_ImplementationHelper.addImplementation(CpmPY, ID_EXTENSION, SERVICE)
