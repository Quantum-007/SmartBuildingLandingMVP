from __future__ import annotations

import pytest

from mpc_optimizer.mpc import solve_dispatch
from mpc_optimizer.scenarios import build_scenario, island_problem


@pytest.fixture(scope="session")
def summer_pepco():
    return build_scenario("summer_heatwave", "pepco", hours=24, mode="grid")


@pytest.fixture(scope="session")
def winter_bge():
    return build_scenario("winter_polar_vortex", "bge", hours=24, mode="grid")


@pytest.fixture(scope="session")
def summer_mpc(summer_pepco):
    result = solve_dispatch(summer_pepco)
    assert result.success, result.message
    return result


@pytest.fixture(scope="session")
def winter_mpc(winter_bge):
    result = solve_dispatch(winter_bge)
    assert result.success, result.message
    return result


@pytest.fixture(scope="session")
def summer_island():
    grid = build_scenario("summer_heatwave", "pepco", hours=24, mode="grid")
    return island_problem(grid, stressed=True)
