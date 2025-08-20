import uno
import unohelper
from com.sun.star.task import XJobExecutor

import sys,gettext,locale
from os.path import abspath,dirname,join,realpath

import easymacromin as app


ID_EXTENSION = 'org.cpmpy.zaz'
SERVICE = ('com.sun.star.task.Job',)

APPNAME = 'cpmpy'
#PATH_EXT = app.paths.extension(ID_EXTENSION)
#PATH_LOCALES = app.paths.join(PATH_EXT, 'locales')
PATH_EXT = abspath(dirname(realpath(__file__)))
PATH_LOCALES = join(PATH_EXT, "locales")


t = gettext.translation(APPNAME, PATH_LOCALES)
_ = t.gettext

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

TOOLBAR_NAME = f'{ID_EXTENSION}_toolbar_lo'


class ToolBarEvents():

    def button_action(self, event, name):
        data = name.split('_')
        args = data[1]

        doc = app.active
        selection = app.current_selection
        name = selection.ImplementationName.lower()

        try:
            opt = {'Symbols': args}
            app.execute_dispatch(doc, 'InsertSymbol', opt)
            if args in SYMBOLS2 and name in MOVECURSOR:
                app.execute_dispatch(doc, 'GoLeft')
        except Exception as e:
            msg = f'UNO: {name}'
            app.log.error(msg)
            app.log.error(e)

        return


@app.catch_exception
def _create_toolbar(symbols):
    buttons = []
    pushbutton = dict(
        Type = 'PushButton',
        Name = 'cmd_{}',
        Label = '',
        Width = 25,
    )

    for s in symbols:
        data = s.split(' - ')
        pb = pushbutton.copy()
        pb['Label'] = data[0]
        pb['Name'] = pb['Name'].format(data[0])
        buttons.append(pb)

    doc = app.active
    lm = app.layout_manager(doc)
    lm.create(TOOLBAR_NAME, buttons, ToolBarEvents)
    print('ok')
    return


class Events():

    def __init__(self, dialog):
        self.d = dialog

    def cmd_add_action(self, event):
        symbol = self.d.txt_symbol.Model.Text.strip()
        name = self.d.txt_name.Model.Text.strip()

        if not symbol:
            msg = 'The new symbol is required'
            app.msgbox(msg)
            return

        if len(symbol) > 2:
            msg = 'The maximum length is two'
            app.msgbox(msg)
            return

        if not name:
            msg = 'The name of symbol is required'
            app.msgbox(msg)
            return

        symbols = self.d.lst_symbols.Model.StringItemList
        for s in symbols:
            if s.split(' - ')[0] == symbol:
                msg = 'Symbol already exists'
                app.msgbox(msg)
                return
        self.d.lst_symbols.Model.insertItemText(self.d.lst_symbols.ItemCount, f'{symbol} - {name}')

        self.d.txt_symbol.Model.Text = ''
        self.d.txt_name.Model.Text = ''

        return

    def cmd_save_action(self, event):
        symbols = self.d.lst_symbols.Model.StringItemList
        app.settings_save(ID_EXTENSION, {'symbols': symbols})
        self.d.close()
        _create_toolbar(symbols)
        return

    def lst_symbols_double_click(self, event):
        pos = self.d.lst_symbols.SelectedItemPos
        if pos > -1:
            self.d.lst_symbols.Model.removeItem(pos)
            updated_syms = self.d.lst_symbols.Model.StringItemList
            app.settings_save(ID_EXTENSION, {'symbols': updated_syms})
            _create_toolbar(updated_syms)
        return


class CpmPY(unohelper.Base, XJobExecutor):

    def __init__(self, ctx):
        self.ctx = ctx

    def _add_new_symbol(self):
        properties = {
            'Title': _('Add New Symbol'),
            'Width': 200,
            'Height': 180,
        }
        dialog = app.create_dialog_box(properties)
        dialog.events = Events

        properties = {
            'Type': 'Label',
            'Name': 'lbl_symbol',
            'Label': _('New symbol: '),
            'VerticalAlign': 1,
            'Width': 50,
            'Height': 15,
            'X': 5,
            'Y': 5,
            #  'Border': 1,
        }
        dialog.add_control(properties)

        properties = {
            'Type': 'Label',
            'Name': 'lbl_name',
            'Label': _('Symbol name: '),
            'VerticalAlign': 1,
            'Width': 50,
            'Height': 15,
            'X': 5,
            'Y': 25,
            #  'Border': 1,
        }
        dialog.add_control(properties)

        properties = {
            'Type': 'Label',
            'Name': 'lbl_symbols',
            'Label': _("Current Symbols: (Double click on an item to remove it)"),
            'VerticalAlign': 1,
            'Width': 170,
            'Height': 15,
            'X': 5,
            'Y': 65,
            #  'Border': 1,
        }
        dialog.add_control(properties)

        properties = {
            'Type': 'Text',
            'Name': 'txt_symbol',
            'Width': 50,
            'Height': 15,
            'X': 60,
            'Y': 5,
        }
        dialog.add_control(properties)

        properties = {
            'Type': 'Text',
            'Name': 'txt_name',
            'Width': 100,
            'Height': 15,
            'X': 60,
            'Y': 25,
        }
        dialog.add_control(properties)

        properties = {
            'Type': 'Button',
            'Name': 'cmd_add',
            'Label': _('Add'),
            'Width': 50,
            'Height': 15,
            'X': 60,
            'Y': 45,
        }
        dialog.add_control(properties)

        properties = {
            'Type': 'ListBox',
            'Name': 'lst_symbols',
            'Width': 100,
            'Height': 60,
            'X': 60,
            'Y': 80,
        }
        lst = dialog.add_control(properties)
        symbols = app.settings_read(ID_EXTENSION).get('symbols', ())
        lst.Model.StringItemList = symbols

        properties = {
            'Type': 'Button',
            'Name': 'cmd_save',
            'Label': _('Save'),
            'Width': 50,
            'Height': 15,
            'X': 60,
            'Y': 160,
        }
        dialog.add_control(properties)

        dialog.open()
        #  app.log.info('New Symbol')
        return

    def trigger(self, args):
        if args == 'addsymbol':
            self._add_new_symbol()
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
