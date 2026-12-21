"""Maryland solar/load probabilistic forecaster and PJM wholesale bidding engine."""

from market_forecast.forecaster import (
    ForecastResult,
    SiteConfig,
    evaluate_forecast,
    forecast,
    persistence_baseline,
)
from market_forecast.pjm_bidding import (
    BatteryAsset,
    BidPlan,
    run_benchmark,
    solve_bids,
)

__all__ = [
    "BatteryAsset",
    "BidPlan",
    "ForecastResult",
    "SiteConfig",
    "evaluate_forecast",
    "forecast",
    "persistence_baseline",
    "run_benchmark",
    "solve_bids",
]

__version__ = "1.0.0"
