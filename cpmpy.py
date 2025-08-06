import uno
import unohelper
from com.sun.star.task import XJobExecutor


import easymacromin as app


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


class CpmPY(unohelper.Base, XJobExecutor):

    def __init__(self, ctx):
        self.ctx = ctx

    @app.catch_exception
    def trigger(self, args):
        doc = app.active
        #  type_doc = app.get_type(doc)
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

        #  cursor = doc.CurrentController.ViewCursor
        #  doc.Text.insertString(cursor, SYMBOLS[args], False)
        #  if args in SYMBOLS2:
            #  cursor.goLeft(1, False)
        return


g_ImplementationHelper = unohelper.ImplementationHelper()
g_ImplementationHelper.addImplementation(CpmPY, ID_EXTENSION, SERVICE)
