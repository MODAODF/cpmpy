#
# This file is part of the LibreOffice project.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.
#

PRJNAME = cpmpy
VERNUM = `cat VERSION`

FILES = \
    Addons.xcu \
    META-INF/manifest.xml \
    description.xml \
    description/ \
    images/ \
    registration/ \
    pythonpath/ \
    Office/ \
    VERSION \
    cpmpy.py

all: $(FILES)
	$(shell ./update_version.sh)
	zip -r $(PRJNAME)-$(VERNUM).oxt $(FILES) VERSION locales

pot:
	pygettext3 --output-dir locales -o cpmpy.pot cpmpy.py
