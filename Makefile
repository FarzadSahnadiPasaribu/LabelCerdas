# Linux/Docker. On Windows use: python tasks.py <target>
PY ?= python

.PHONY: setup check test-ocr app synth data-validate experiments
setup check test-ocr app synth data-validate experiments:
	$(PY) tasks.py $@
