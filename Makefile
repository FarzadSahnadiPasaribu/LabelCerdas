# Linux/Docker. On Windows use: python tasks.py <target>
PY ?= python

.PHONY: setup check test-ocr app synth data-validate experiments landing-data
setup check test-ocr app synth data-validate experiments landing-data:
	$(PY) tasks.py $@
