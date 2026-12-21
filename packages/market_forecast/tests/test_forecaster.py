"""Physical bounds, quantile order, and accuracy versus persistence."""

from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np
import pytest

from market_forecast.forecaster import (
    MARYLAND_LAT,
    MARYLAND_LON,
    MARYLAND_TZ,
    SiteConfig,
    clear_sky_ghi_series,
    commercial_load_kw,
    cooling_degree,
    evaluate_forecast,
    fifteen_minute_index,
    forecast,
    heating_degree,
    neighborhood_load_kw,
    persistence_baseline,
    pv_ac_power_kw,
    solar_position,
    total_load_kw,
)


def test_site_is_bethesda_silver_spring():
    assert MARYLAND_LAT == pytest.approx(39.0)
    assert MARYLAND_LON == pytest.approx(-77.1)


def test_horizon_is_15_minute_24_and_48(start):
    idx24 = fifteen_minute_index(start, 24)
    idx48 = fifteen_minute_index(start, 48)
    assert len(idx24) == 96
    assert len(idx48) == 192
    assert idx48[1] - idx48[0] == timedelta(minutes=15)


def test_clear_sky_zero_at_night(start, site):
    night = datetime(2026, 7, 13, 1, 0, tzinfo=MARYLAND_TZ)
    _, elevation, _ = solar_position(night, site.latitude, site.longitude)
    assert elevation < 0.0
    ghi = clear_sky_ghi_series([night], site.latitude, site.longitude)
    assert ghi[0] == 0.0


def test_clear_sky_positive_at_solar_noon(site):
    noon = datetime(2026, 7, 13, 13, 0, tzinfo=MARYLAND_TZ)
    _, elevation, _ = solar_position(noon, site.latitude, site.longitude)
    ghi = clear_sky_ghi_series([noon], site.latitude, site.longitude)
    assert elevation > 0.6
    assert ghi[0] > 600.0


def test_pv_zero_when_ghi_zero():
    power = pv_ac_power_kw(np.array([0.0, 0.0]), np.array([22.0, 30.0]))
    assert np.all(power == 0.0)


def test_temperature_derating_reduces_hot_pv():
    ghi = np.array([900.0, 900.0])
    cool = pv_ac_power_kw(ghi[:1], np.array([15.0]))
    hot = pv_ac_power_kw(ghi[:1], np.array([36.0]))
    assert hot[0] < cool[0]
    assert hot[0] > 0.0


def test_degree_days_non_negative():
    temps = np.array([-4.0, 18.3, 31.0])
    assert np.all(heating_degree(temps) >= 0.0)
    assert np.all(cooling_degree(temps) >= 0.0)
    assert heating_degree(31.0) == 0.0
    assert cooling_degree(-4.0) == 0.0


def test_loads_non_negative_and_weekday_above_weekend():
    site = SiteConfig()
    monday_evening = datetime(2026, 7, 13, 19, 0, tzinfo=MARYLAND_TZ)
    sunday_evening = datetime(2026, 7, 12, 19, 0, tzinfo=MARYLAND_TZ)
    monday_midday = datetime(2026, 7, 13, 13, 0, tzinfo=MARYLAND_TZ)
    sunday_midday = datetime(2026, 7, 12, 13, 0, tzinfo=MARYLAND_TZ)
    for ts in (monday_evening, sunday_evening, monday_midday, sunday_midday):
        assert commercial_load_kw(ts, 29.0, site) >= 0.0
        assert neighborhood_load_kw(ts, 29.0, site) >= 0.0
        assert total_load_kw(ts, 29.0, site) >= 0.0
    assert commercial_load_kw(monday_midday, 29.0, site) > commercial_load_kw(sunday_midday, 29.0, site)
    assert neighborhood_load_kw(monday_evening, 29.0, site) > 0.0


def test_cdd_increases_neighborhood_load():
    ts = datetime(2026, 7, 13, 16, 0, tzinfo=MARYLAND_TZ)
    mild = neighborhood_load_kw(ts, 20.0)
    hot = neighborhood_load_kw(ts, 34.0)
    assert hot > mild


def test_forecast_shapes_and_quantile_order(issued_forecast, site):
    fcst = issued_forecast
    assert fcst.n_steps == 192
    assert fcst.step_minutes == 15
    assert fcst.horizon_hours == 48
    for band in (fcst.solar_kw, fcst.load_kw, fcst.net_load_kw):
        assert band.p10.shape == (192,)
        assert np.all(band.p10 <= band.p50 + 1e-9)
        assert np.all(band.p50 <= band.p90 + 1e-9)
    assert np.all(fcst.load_kw.p10 >= -1e-9)
    assert np.all(fcst.load_kw.p50 >= 0.0)
    assert np.all(fcst.solar_kw.p10 >= -1e-9)
    assert np.all(fcst.solar_kw.p90 <= site.pv_capacity_kw + 1e-6)


def test_zero_night_solar_all_quantiles(issued_forecast):
    night = issued_forecast.ghi_wm2 <= 1.0
    assert night.any()
    assert np.all(issued_forecast.solar_kw.p10[night] == 0.0)
    assert np.all(issued_forecast.solar_kw.p50[night] == 0.0)
    assert np.all(issued_forecast.solar_kw.p90[night] == 0.0)


def test_24h_forecast_supported(start):
    fcst = forecast(start, horizon_hours=24, seed=7)
    assert fcst.n_steps == 96
    assert np.all(fcst.load_kw.p50 >= 0.0)


def test_invalid_horizon_rejected(start):
    with pytest.raises(ValueError):
        forecast(start, horizon_hours=12)


def test_persistence_requires_one_day():
    with pytest.raises(ValueError):
        persistence_baseline(np.ones(10), 96)


def test_forecast_beats_persistence_baseline(scored):
    fcst, report, artifacts = scored
    assert report.solar.mae < report.persistence_solar.mae
    assert report.load.mae < report.persistence_load.mae
    assert report.solar.rmse < report.persistence_solar.rmse
    assert report.load.rmse < report.persistence_load.rmse
    assert report.solar.crps < report.persistence_solar.crps
    assert report.load.crps < report.persistence_load.crps
    assert report.beats_persistence()
    assert artifacts["truth_solar"].shape == (fcst.n_steps,)
    assert np.all(artifacts["truth_load"] >= 0.0)
    night = fcst.ghi_wm2 <= 1.0
    assert np.all(artifacts["truth_solar"][night] == 0.0)


def test_calibrated_coverage_is_reasonable(scored):
    _, report, _ = scored
    # Calibrated 80% bands should not collapse or explode.
    assert 0.55 <= report.solar.coverage_80 <= 0.98
    assert 0.55 <= report.load.coverage_80 <= 0.98


def test_uncertainty_widens_with_lead_time(issued_forecast):
    solar_width = issued_forecast.solar_kw.p90 - issued_forecast.solar_kw.p10
    load_width = issued_forecast.load_kw.p90 - issued_forecast.load_kw.p10
    day = issued_forecast.ghi_wm2 > 50.0
    first = day[:48]
    last = day[-48:]
    if first.any() and last.any():
        assert solar_width[-48:][last].mean() >= solar_width[:48][first].mean() * 0.85
    assert load_width[-24:].mean() > load_width[:24].mean()
