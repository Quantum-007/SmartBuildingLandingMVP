from feeder_twin.loads import day_ahead_snapshots, snapshot_loads
from feeder_twin.types import Season
from feeder_twin.weather import apply_cloud_transient, generate_weather


def test_weather_seasons_have_expected_climate():
    summer = generate_weather(Season.SUMMER_HEATWAVE, hours=24, seed=1)
    winter = generate_weather(Season.WINTER_FREEZE, hours=24, seed=1)
    shoulder = generate_weather(Season.SHOULDER, hours=24, seed=1)
    assert max(p.temp_c for p in summer) > 30.0
    assert min(p.temp_c for p in winter) < 0.0
    assert 8.0 < sum(p.temp_c for p in shoulder) / 24.0 < 22.0
    assert max(p.ghi_wm2 for p in summer) > max(p.ghi_wm2 for p in winter)
    assert summer[0].hour == 0
    assert all(p.ghi_wm2 >= 0.0 for p in summer)


def test_weather_reproducible_with_seed():
    a = generate_weather("summer_heatwave", hours=12, seed=99)
    b = generate_weather("summer_heatwave", hours=12, seed=99)
    c = generate_weather("summer_heatwave", hours=12, seed=100)
    assert [p.temp_c for p in a] == [p.temp_c for p in b]
    assert [p.ghi_wm2 for p in a] != [p.ghi_wm2 for p in c]


def test_cloud_transient_reduces_ghi():
    weather = generate_weather(Season.SUMMER_HEATWAVE, hours=24, seed=3)
    cloudy = apply_cloud_transient(weather, 13, depth=0.8)
    assert cloudy[13].ghi_wm2 < weather[13].ghi_wm2
    assert cloudy[12].ghi_wm2 == weather[12].ghi_wm2


def test_day_profile_covers_all_buses(maryland):
    weather = generate_weather(Season.SUMMER_HEATWAVE, hours=24, seed=5)
    snaps = day_ahead_snapshots(maryland, weather)
    assert len(snaps) == 24
    snap = snapshot_loads(maryland, weather[13])
    assert set(snap.p_kw) == {b.idx for b in maryland.buses}
    building = next(b for b in maryland.buses if b.kind.value == "smart_building")
    # Shoulder / high-GHI hours can drive the flagship building into export.
    midday = snaps[11]
    assert midday.solar_kw[building.idx] > 0.0
    shoulder = generate_weather(Season.SHOULDER, hours=24, seed=5)
    shoulder_snaps = day_ahead_snapshots(maryland, shoulder)
    assert any(s.building_export_kw > 0.0 or s.p_kw[building.idx] < 0.0 for s in shoulder_snaps)
