from feeder_twin.thermal import TransformerThermalModel, simulate_thermal_trace


def test_ultimate_temperatures_increase_with_load():
    model = TransformerThermalModel(rating_kva=500.0)
    tops = []
    hots = []
    for k in (0.4, 0.7, 1.0, 1.2, 1.4):
        top, hot = model.ultimate_temperatures(k, ambient_c=30.0)
        tops.append(top)
        hots.append(hot)
    assert tops == sorted(tops)
    assert hots == sorted(hots)
    assert all(hots[i] < hots[i + 1] for i in range(len(hots) - 1))
    assert all(tops[i] < tops[i + 1] for i in range(len(tops) - 1))


def test_hot_spot_rises_monotonically_after_load_step():
    model = TransformerThermalModel(rating_kva=1000.0)
    model.reset(ambient_c=25.0, load_factor=0.3)
    temps = [model.hot_spot_c]
    oils = [model.top_oil_c]
    for _ in range(12):
        state = model.step(dt_h=0.25, load_kva=1200.0, ambient_c=25.0)
        temps.append(state.hot_spot_c)
        oils.append(state.top_oil_c)
    assert all(temps[i] <= temps[i + 1] + 1e-9 for i in range(len(temps) - 1))
    assert all(oils[i] <= oils[i + 1] + 1e-9 for i in range(len(oils) - 1))
    assert temps[-1] > temps[0]
    assert model.snapshot(1.2).overload


def test_higher_load_trace_ends_hotter():
    ambient = [32.0] * 8
    mild = simulate_thermal_trace(750.0, [300.0] * 8, ambient)
    heavy = simulate_thermal_trace(750.0, [900.0] * 8, ambient)
    assert heavy[-1].hot_spot_c > mild[-1].hot_spot_c
    assert heavy[-1].top_oil_c > mild[-1].top_oil_c


def test_overload_and_emergency_flags():
    model = TransformerThermalModel(rating_kva=100.0)
    model.reset(40.0, 1.6)
    state = model.snapshot(1.6)
    assert state.overload
    # Drive a long emergency overload.
    for _ in range(24):
        state = model.step(1.0, 180.0, 40.0)
    assert state.hot_spot_c > 110.0
    assert state.hotspot_alarm
