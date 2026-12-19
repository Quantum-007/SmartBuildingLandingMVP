from __future__ import annotations

import pytest

from feeder_twin.network import build_maryland_feeder, build_two_bus_feeder


@pytest.fixture
def maryland():
    return build_maryland_feeder()


@pytest.fixture
def two_bus():
    return build_two_bus_feeder()
