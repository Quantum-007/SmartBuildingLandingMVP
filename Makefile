.PHONY: test test-python test-frontend build up install

PYTHON ?= python3
PIP ?= $(PYTHON) -m pip

install:
	$(PIP) install -r backend/requirements.txt
	$(PIP) install -e "packages/feeder_twin[dev]"
	$(PIP) install -e "packages/mpc_optimizer[dev]"
	$(PIP) install -e "packages/telemetry_stream[dev]"
	$(PIP) install -e "packages/protocol_gateway[dev]"
	cd frontend && npm install

test-python:
	cd packages/feeder_twin && $(PYTHON) -m pytest -q -p no:asyncio
	cd packages/mpc_optimizer && $(PYTHON) -m pytest -q -p no:asyncio
	cd packages/telemetry_stream && $(PYTHON) -m pytest -q
	cd packages/protocol_gateway && $(PYTHON) -m pytest -q -p no:asyncio
	cd backend && $(PYTHON) -m pytest tests -q -p no:asyncio
	$(PYTHON) -m pytest tests -q -p no:asyncio

test-frontend:
	cd frontend && npm test

test: test-python test-frontend

build:
	cd frontend && npm run build

up:
	$(PYTHON) backend/src/main.py &
	cd frontend && npm run dev
