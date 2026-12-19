from feeder_twin.islanding import black_start_sequence, evaluate_island
from feeder_twin.loads import snapshot_loads
from feeder_twin.types import Season
from feeder_twin.weather import generate_weather


def test_black_start_prioritizes_critical_nodes(maryland):
    order = black_start_sequence(maryland)
    assert order[0].startswith("Quantum Estate")
    assert "Clinic" in order[1]
    assert "Civic" in order[2]


def test_island_evaluation_returns_structured_report(maryland):
    weather = generate_weather(Season.SUMMER_HEATWAVE, hours=24, seed=4)[11]
    snap = snapshot_loads(maryland, weather, building_battery_kw=0.0)
    loaded = maryland.with_injections(snap.p_kw, snap.q_kvar)
    building_bus = next(b for b in maryland.buses if b.kind.value == "smart_building")
    report = evaluate_island(loaded, snap, available_kw=building_bus.battery_kw)
    assert isinstance(report.served_buses, list)
    assert report.frequency_hz > 0.0
    assert report.min_v_pu >= 0.0
    clinic = next(b.idx for b in maryland.buses if b.kind.value == "clinic")
    civic = next(b.idx for b in maryland.buses if b.kind.value == "community_center")
    building = next(b.idx for b in maryland.buses if b.kind.value == "smart_building")
    assert report.black_start_ok
    assert building in report.served_buses
    assert clinic in report.served_buses
    assert civic in report.served_buses
    assert 59.3 <= report.frequency_hz <= 60.5
