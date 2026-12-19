from datetime import datetime

import pytest

from src.services.maryland_rates import (
    commodity_rate,
    community_solar_credit_rate,
    get_utility,
    is_weekend_or_holiday,
    list_utilities,
    net_metering_credit_rate,
    price_interval,
    retail_rate,
    season_for,
    tou_period,
)


def test_lists_major_maryland_utilities():
    ids = {utility['id'] for utility in list_utilities()}
    assert ids == {'pepco', 'bge', 'delmarva', 'potomac_edison', 'smeco'}


def test_unknown_utility_raises():
    with pytest.raises(ValueError):
        get_utility('coned')


def test_summer_and_winter_seasons():
    assert season_for(datetime(2026, 7, 15, 12)) == 'summer'
    assert season_for(datetime(2026, 1, 15, 12)) == 'winter'
    assert season_for(datetime(2026, 6, 1, 0)) == 'summer'
    assert season_for(datetime(2026, 10, 1, 0)) == 'winter'


def test_pepco_summer_on_peak_weekday():
    # Wednesday July 15 2026, 4 p.m. is Pepco summer on-peak (2-7 p.m.)
    dt = datetime(2026, 7, 15, 16)
    assert tou_period(dt, 'pepco') == 'on_peak'
    assert retail_rate(dt, 'pepco', 'residential_tou') == 0.41


def test_pepco_summer_off_peak_morning():
    dt = datetime(2026, 7, 15, 10)
    assert tou_period(dt, 'pepco') == 'off_peak'
    assert retail_rate(dt, 'pepco', 'residential_tou') == 0.18


def test_weekends_are_off_peak():
    saturday = datetime(2026, 7, 18, 16)
    assert saturday.weekday() == 5
    assert is_weekend_or_holiday(saturday)
    assert tou_period(saturday, 'pepco') == 'off_peak'


def test_bge_summer_peak_window_differs_from_pepco():
    # 2:30 p.m. is Pepco peak but BGE summer peak starts at 3 p.m.
    dt = datetime(2026, 7, 15, 14)
    assert tou_period(dt, 'pepco') == 'on_peak'
    assert tou_period(dt, 'bge') == 'off_peak'


def test_net_metering_annual_payout_uses_commodity_rate():
    dt = datetime(2026, 7, 15, 16)
    assert net_metering_credit_rate(dt, 'pepco', 'annual_payout') == commodity_rate(dt, 'pepco')
    assert commodity_rate(dt, 'pepco') < retail_rate(dt, 'pepco', 'residential_tou')


def test_indefinite_accrual_credits_full_retail():
    dt = datetime(2026, 7, 15, 16)
    assert net_metering_credit_rate(dt, 'pepco', 'indefinite_accrual') == retail_rate(dt, 'pepco', 'residential_tou')


def test_community_solar_credit_matches_commodity():
    dt = datetime(2026, 1, 12, 18)
    assert community_solar_credit_rate(dt, 'bge') == commodity_rate(dt, 'bge')


def test_price_interval_community_share_saves_neighbors_money():
    dt = datetime(2026, 7, 15, 16)
    priced = price_interval(
        dt,
        'pepco',
        import_kwh=10,
        export_kwh=5,
        community_export_kwh=20,
        community_import_kwh=20,
        rate_class='commercial',
        accrual_method='annual_payout',
        community_share_rate=0.12,
    )
    assert priced['grid_import_cost_usd'] == round(10 * priced['retail_rate_usd_per_kwh'], 4)
    assert priced['neighbor_savings_usd'] > 0
    assert priced['community_export_revenue_usd'] == 2.4
    assert priced['tou_period'] == 'on_peak'
