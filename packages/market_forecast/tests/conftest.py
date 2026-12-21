"""Shared fixtures for the market forecast package."""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import pytest

PACKAGES_DIR = Path(__file__).resolve().parents[2]
if str(PACKAGES_DIR) not in sys.path:
    sys.path.insert(0, str(PACKAGES_DIR))

from market_forecast.forecaster import MARYLAND_TZ, SiteConfig, evaluate_forecast
from market_forecast.pjm_bidding import BatteryAsset, default_forecast, solve_bids, tariff_only_dispatch


@pytest.fixture(scope="session")
def start() -> datetime:
    return datetime(2026, 7, 13, 0, 0, tzinfo=MARYLAND_TZ)


@pytest.fixture(scope="session")
def site() -> SiteConfig:
    return SiteConfig()


@pytest.fixture(scope="session")
def battery() -> BatteryAsset:
    return BatteryAsset()


@pytest.fixture(scope="session")
def issued_forecast(start, site):
    return default_forecast(horizon_hours=48)


@pytest.fixture(scope="session")
def scored(start, site):
    return evaluate_forecast(start, horizon_hours=48, site=site, seed=7)


@pytest.fixture(scope="session")
def market_plan(issued_forecast, battery):
    return solve_bids(issued_forecast, zone="PEPCO", battery=battery)


@pytest.fixture(scope="session")
def baseline_plan(issued_forecast, battery):
    return tariff_only_dispatch(issued_forecast, zone="PEPCO", battery=battery)
