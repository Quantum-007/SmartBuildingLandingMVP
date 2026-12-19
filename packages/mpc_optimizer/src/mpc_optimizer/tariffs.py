"""Maryland utility tariff library: Pepco MD, BGE, and Delmarva Power.

Rates are representative planning values assembled from published Maryland
TOU / demand-charge structures, COMAR 20.50.10 net-metering practice, and
PJM 5CP capacity-cost allocation. They are intended for dispatch studies,
not for customer billing.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from mpc_optimizer.types import SeasonName, TariffSeries, UtilityName


@dataclass(frozen=True)
class TouWindow:
    start_hour: float
    end_hour: float
    rate_usd_per_kwh: float
    weekdays_only: bool = True


@dataclass(frozen=True)
class UtilityTariff:
    utility: UtilityName
    display_name: str
    summer_offpeak: float
    winter_offpeak: float
    shoulder_offpeak: float
    summer_windows: tuple[TouWindow, ...]
    winter_windows: tuple[TouWindow, ...]
    shoulder_windows: tuple[TouWindow, ...]
    summer_demand_usd_per_kw: float
    winter_demand_usd_per_kw: float
    export_credit_fraction: float
    five_cp_adder_usd_per_kwh: float
    notes: str


PEPCO_MD = UtilityTariff(
    utility="pepco",
    display_name="Pepco Maryland",
    summer_offpeak=0.078,
    winter_offpeak=0.069,
    shoulder_offpeak=0.072,
    summer_windows=(
        TouWindow(12.0, 20.0, 0.186),
        TouWindow(10.0, 12.0, 0.121),
        TouWindow(20.0, 22.0, 0.121),
    ),
    winter_windows=(
        TouWindow(6.0, 10.0, 0.154),
        TouWindow(17.0, 21.0, 0.154),
        TouWindow(10.0, 17.0, 0.108),
    ),
    shoulder_windows=(
        TouWindow(16.0, 20.0, 0.132),
        TouWindow(7.0, 10.0, 0.101),
    ),
    summer_demand_usd_per_kw=16.40,
    winter_demand_usd_per_kw=12.10,
    export_credit_fraction=0.92,
    five_cp_adder_usd_per_kwh=1.35,
    notes="Pepco MD GT-LV / campus TOU planning rates with COMAR net-metering export credit.",
)

BGE = UtilityTariff(
    utility="bge",
    display_name="Baltimore Gas and Electric",
    summer_offpeak=0.081,
    winter_offpeak=0.071,
    shoulder_offpeak=0.075,
    summer_windows=(
        TouWindow(10.0, 20.0, 0.194),
        TouWindow(8.0, 10.0, 0.128),
        TouWindow(20.0, 22.0, 0.128),
    ),
    winter_windows=(
        TouWindow(7.0, 11.0, 0.149),
        TouWindow(17.0, 21.0, 0.149),
        TouWindow(11.0, 17.0, 0.112),
    ),
    shoulder_windows=(
        TouWindow(15.0, 20.0, 0.129),
        TouWindow(7.0, 11.0, 0.104),
    ),
    summer_demand_usd_per_kw=14.85,
    winter_demand_usd_per_kw=11.35,
    export_credit_fraction=0.90,
    five_cp_adder_usd_per_kwh=1.28,
    notes="BGE Schedule GL / campus TOU planning rates with COMAR net-metering export credit.",
)

DELMARVA = UtilityTariff(
    utility="delmarva",
    display_name="Delmarva Power Maryland",
    summer_offpeak=0.074,
    winter_offpeak=0.066,
    shoulder_offpeak=0.070,
    summer_windows=(
        TouWindow(12.0, 20.0, 0.171),
        TouWindow(10.0, 12.0, 0.114),
        TouWindow(20.0, 21.0, 0.114),
    ),
    winter_windows=(
        TouWindow(6.0, 9.0, 0.141),
        TouWindow(17.0, 21.0, 0.141),
        TouWindow(9.0, 17.0, 0.102),
    ),
    shoulder_windows=(
        TouWindow(16.0, 20.0, 0.124),
        TouWindow(7.0, 10.0, 0.098),
    ),
    summer_demand_usd_per_kw=13.20,
    winter_demand_usd_per_kw=10.05,
    export_credit_fraction=0.88,
    five_cp_adder_usd_per_kwh=1.22,
    notes="Delmarva MD GS / campus TOU planning rates with COMAR community-microgrid export credit.",
)

UTILITIES: dict[UtilityName, UtilityTariff] = {
    "pepco": PEPCO_MD,
    "bge": BGE,
    "delmarva": DELMARVA,
}


def get_utility(name: str) -> UtilityTariff:
    key = name.strip().lower()
    aliases = {
        "pepco": "pepco",
        "pepco_md": "pepco",
        "pepcomd": "pepco",
        "bge": "bge",
        "delmarva": "delmarva",
        "dpl": "delmarva",
        "delmarva_md": "delmarva",
    }
    if key not in aliases:
        raise ValueError(f"unknown Maryland utility '{name}', expected pepco, bge, or delmarva")
    return UTILITIES[aliases[key]]  # type: ignore[index]


def season_from_month(month: int) -> SeasonName:
    if month in (6, 7, 8, 9):
        return "summer"
    if month in (12, 1, 2):
        return "winter"
    return "shoulder"


def _in_window(hour: float, window: TouWindow) -> bool:
    if window.start_hour <= window.end_hour:
        return window.start_hour <= hour < window.end_hour
    return hour >= window.start_hour or hour < window.end_hour


def tou_rate(utility: UtilityTariff, season: SeasonName, hour: float, weekday: bool) -> float:
    if season == "summer":
        offpeak, windows = utility.summer_offpeak, utility.summer_windows
    elif season == "winter":
        offpeak, windows = utility.winter_offpeak, utility.winter_windows
    else:
        offpeak, windows = utility.shoulder_offpeak, utility.shoulder_windows
    rate = offpeak
    for window in windows:
        if window.weekdays_only and not weekday:
            continue
        if _in_window(hour, window):
            rate = window.rate_usd_per_kwh
    return rate


def demand_rate(utility: UtilityTariff, season: SeasonName) -> float:
    if season == "summer":
        return utility.summer_demand_usd_per_kw
    return utility.winter_demand_usd_per_kw


def build_tariff_series(
    utility_name: str,
    hour_of_day: np.ndarray,
    *,
    season: SeasonName,
    weekday: bool = True,
    five_cp_hours: tuple[float, float] | None = None,
    ratchet_kw: float = 0.0,
) -> TariffSeries:
    utility = get_utility(utility_name)
    hours = np.asarray(hour_of_day, dtype=float)
    imports = np.array([tou_rate(utility, season, float(h), weekday) for h in hours], dtype=float)
    exports = utility.export_credit_fraction * imports
    mask = np.zeros(hours.size, dtype=bool)
    if five_cp_hours is not None and season == "summer":
        start, end = five_cp_hours
        mask = (hours >= start) & (hours < end)
    return TariffSeries(
        utility=utility.utility,
        import_usd_per_kwh=imports,
        export_usd_per_kwh=exports,
        demand_usd_per_kw=demand_rate(utility, season),
        ratchet_kw=float(ratchet_kw),
        five_cp_mask=mask,
        five_cp_adder_usd_per_kwh=utility.five_cp_adder_usd_per_kwh,
        season=season,
    )


def list_utilities() -> list[dict[str, str | float]]:
    rows = []
    for util in UTILITIES.values():
        rows.append(
            {
                "utility": util.utility,
                "display_name": util.display_name,
                "summer_peak_usd_per_kwh": max(w.rate_usd_per_kwh for w in util.summer_windows),
                "summer_demand_usd_per_kw": util.summer_demand_usd_per_kw,
                "export_credit_fraction": util.export_credit_fraction,
                "notes": util.notes,
            }
        )
    return rows
