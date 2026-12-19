from __future__ import annotations

import pytest

from protocol_gateway.clock import FakeClock
from protocol_gateway.hil.simulator import HilSimulator


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def simulator(clock: FakeClock) -> HilSimulator:
    sim = HilSimulator(seed=11, clock=clock)
    sim.start()
    try:
        yield sim
    finally:
        sim.stop()
