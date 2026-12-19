from __future__ import annotations

import numpy as np

from mpc_optimizer.scenarios import default_assets
from mpc_optimizer.thermal import cop_from_outdoor, discretize_2r2c


def test_discretization_is_stable_and_consistent():
    assets = default_assets("summer_heatwave")
    model = discretize_2r2c(assets.thermal, 0.25)
    eig = np.linalg.eigvals(model.ad)
    assert np.all(np.abs(eig) < 1.0)
    tz, tm = assets.thermal.t_z0_c, assets.thermal.t_m0_c
    tz2, tm2 = model.step(tz, tm, 0.0, 24.0)
    # Free response toward outdoor / internal equilibrium stays finite.
    assert 10.0 < tz2 < 40.0
    assert 10.0 < tm2 < 40.0


def test_heating_raises_zone_temperature():
    assets = default_assets("winter_polar_vortex")
    model = discretize_2r2c(assets.thermal, 0.25)
    tz_heat, _ = model.step(20.0, 20.0, 80.0, -8.0)
    tz_cool, _ = model.step(20.0, 20.0, -80.0, -8.0)
    assert tz_heat > tz_cool


def test_heat_pump_cop_falls_in_extreme_weather():
    cop_cool_hot, _ = cop_from_outdoor(np.array([38.0]))
    cop_cool_mild, _ = cop_from_outdoor(np.array([26.0]))
    _, cop_heat_cold = cop_from_outdoor(np.array([-12.0]))
    _, cop_heat_mild = cop_from_outdoor(np.array([6.0]))
    assert cop_cool_hot[0] < cop_cool_mild[0]
    assert cop_heat_cold[0] < cop_heat_mild[0]
