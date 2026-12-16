#/***************************************************************************
# ClassAccuracyMain
#
# Manually review the accuracy of a classification
#							 -------------------
#		begin				: 2015-08-15
#		git sha				: $Format:%H$
#		copyright			: (C) 2015 by Pete Bunting
#		email				: pfb@aber.ac.uk
# ***************************************************************************/
#
#/***************************************************************************
# *                                                                         *
# *   Licensed under the Apache License, Version 2.0 (the "License");       *
# *   you may not use this file except in compliance with the License.      *
# *   You may obtain a copy of the License at                               *
# *                                                                         *
# *       http://www.apache.org/licenses/LICENSE-2.0                        *
# *                                                                         *
# *   Unless required by applicable law or agreed to in writing, software   *
# *   distributed under the License is distributed on an "AS IS" BASIS,     *
# *   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or       *
# *   implied. See the License for the specific language governing          *
# *   permissions and limitations under the License.                        *
# *                                                                         *
# ***************************************************************************/

#################################################
# Edit the following to match your sources lists
#################################################


#Add iso code for any locales you want to support here (space separated)
# default is no locales
# LOCALES = af
LOCALES =

# If locales are enabled, set the name of the lrelease binary on your system.
LRELEASE = lrelease


# translation
SOURCES = \
	__init__.py \
	rsgisclassacc.py \
	rsgisclassacc_dialog.py

# Name of the plugin folder in the package. plugins.qgis.org requires new
# plugins to use a lowercase, PEP 8 compliant name.
PLUGINNAME = classaccuracy

PY_FILES = \
	rsgisclassacc.py \
	rsgisclassacc_dialog.py \
	__init__.py

#UI_FILES =

EXTRAS = icon.png metadata.txt LICENSE

PEP8EXCLUDE=pydev,conf.py,third_party,ui


#################################################
# Normally you would not need to edit below here
#################################################

HELP = help/build/html

PLUGIN_UPLOAD = $(CURDIR)/plugin_upload.py

PLUGIN_VERSION := $(shell sed -n 's/^version=//p' metadata.txt)

DIST = $(CURDIR)/../dist

PACKAGE_ZIP = $(DIST)/$(PLUGINNAME)-$(PLUGIN_VERSION).zip

# Linux default; override on macOS e.g. make deploy QGISDIR="Library/Application Support/QGIS/QGIS3/profiles/default"
QGISDIR ?= .local/share/QGIS/QGIS3/profiles/default

default: package

%.qm : %.ts
	$(LRELEASE) $<

test: transcompile
	@echo
	@echo "----------------------"
	@echo "Regression Test Suite"
	@echo "----------------------"

	@PYTHONPATH=$(CURDIR)/..:$(PYTHONPATH) \
		QGIS_DEBUG=0 \
		QGIS_LOG_FILE=/dev/null \
		python3 -m pytest -v test

deploy: doc transcompile
	@echo
	@echo "------------------------------------------"
	@echo "Deploying plugin to your QGIS profile."
	@echo "------------------------------------------"
	mkdir -p "$(HOME)/$(QGISDIR)/python/plugins/$(PLUGINNAME)"
	cp -vf $(PY_FILES) "$(HOME)/$(QGISDIR)/python/plugins/$(PLUGINNAME)"
	cp -vf $(EXTRAS) "$(HOME)/$(QGISDIR)/python/plugins/$(PLUGINNAME)"
	cp -vfr i18n "$(HOME)/$(QGISDIR)/python/plugins/$(PLUGINNAME)"
	if [ -d "$(HELP)" ]; then cp -vfr $(HELP) "$(HOME)/$(QGISDIR)/python/plugins/$(PLUGINNAME)/help"; fi

# The dclean target removes compiled python files from plugin directory
# also deletes any .git entry
dclean:
	@echo
	@echo "-----------------------------------"
	@echo "Removing any compiled python files."
	@echo "-----------------------------------"
	find "$(HOME)/$(QGISDIR)/python/plugins/$(PLUGINNAME)" -iname "*.pyc" -delete
	find "$(HOME)/$(QGISDIR)/python/plugins/$(PLUGINNAME)" -iname "__pycache__" -prune -exec rm -Rf {} \;
	find "$(HOME)/$(QGISDIR)/python/plugins/$(PLUGINNAME)" -iname ".git" -prune -exec rm -Rf {} \;


derase:
	@echo
	@echo "-------------------------"
	@echo "Removing deployed plugin."
	@echo "-------------------------"
	rm -Rf "$(HOME)/$(QGISDIR)/python/plugins/$(PLUGINNAME)"

package:
	# Build the zip to upload to plugins.qgis.org from the working tree:
	# $(DIST)/$(PLUGINNAME)-<version>.zip, holding a single $(PLUGINNAME)/
	# folder with only the files QGIS needs at runtime (no tests, build files,
	# __pycache__ or hidden files).
	@echo
	@echo "------------------------------------"
	@echo "Creating plugin zip package."
	@echo "------------------------------------"
	rm -rf "$(DIST)/$(PLUGINNAME)" "$(PACKAGE_ZIP)"
	mkdir -p "$(DIST)/$(PLUGINNAME)"
	cp $(PY_FILES) $(EXTRAS) "$(DIST)/$(PLUGINNAME)"
	cp ../README.md "$(DIST)/$(PLUGINNAME)"
	cd "$(DIST)" && zip -9rX "$(PACKAGE_ZIP)" "$(PLUGINNAME)"
	rm -rf "$(DIST)/$(PLUGINNAME)"
	@echo "Created package: $(PACKAGE_ZIP)"

zip: package

upload: package
	@echo
	@echo "-------------------------------------"
	@echo "Uploading plugin to QGIS Plugin repo."
	@echo "-------------------------------------"
	python3 $(PLUGIN_UPLOAD) "$(PACKAGE_ZIP)"

transup:
	@echo
	@echo "------------------------------------------------"
	@echo "Updating translation files with any new strings."
	@echo "------------------------------------------------"
	@chmod +x scripts/update-strings.sh
	@scripts/update-strings.sh $(LOCALES)

transcompile:
	@echo
	@echo "----------------------------------------"
	@echo "Compiled translation files to .qm files."
	@echo "----------------------------------------"
	@chmod +x scripts/compile-strings.sh
	@scripts/compile-strings.sh $(LRELEASE) $(LOCALES)

transclean:
	@echo
	@echo "------------------------------------"
	@echo "Removing compiled translation files."
	@echo "------------------------------------"
	rm -f i18n/*.qm

clean:
	@echo
	@echo "------------------------------------"
	@echo "Removing built plugin packages"
	@echo "------------------------------------"
	rm -rf "$(DIST)"

doc:
	@echo
	@echo "------------------------------------"
	@echo "Building documentation using sphinx."
	@echo "------------------------------------"
	cd help && $(MAKE) html

pylint:
	@echo
	@echo "-----------------"
	@echo "Pylint violations"
	@echo "-----------------"
	@pylint --reports=n --rcfile=pylintrc $(PY_FILES) || true

pep8:
	@echo
	@echo "-----------"
	@echo "PEP8 issues"
	@echo "-----------"
	@pycodestyle --repeat --ignore=E203,E121,E122,E123,E124,E125,E126,E127,E128 --exclude=$(PEP8EXCLUDE) . || true
	@echo "-----------"
	@echo "Ignored in PEP8 check:"
	@echo $(PEP8EXCLUDE)
