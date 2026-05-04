PYTHON ?= python3

.PHONY: setup build build-all test status ats

setup:
	$(PYTHON) scripts/career.py setup

build:
	$(PYTHON) scripts/career.py build

build-all:
	$(PYTHON) scripts/compile_all.py

status:
	$(PYTHON) scripts/career.py status

ats:
	$(PYTHON) scripts/career.py ats

test:
	PYTHONPATH=src $(PYTHON) -m unittest discover -s tests -v
