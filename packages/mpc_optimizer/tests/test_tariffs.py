from __future__ import annotations

import numpy as np

from mpc_optimizer.tariffs import build_tariff_series, get_utility, list_utilities, tou_rate


def test_three_maryland_utilities_are_registered():
    names = {row["utility"] for row in list_utilities()}
    assert names == {"pepco", "bge", "delmarva"}


def test_summer_peak_exceeds_offpeak_for_each_utility():
    for name in ("pepco", "bge", "delmarva"):
        util = get_utility(name)
        peak = tou_rate(util, "summer", 15.0, weekday=True)
        off = tou_rate(util, "summer", 3.0, weekday=True)
        assert peak > off


def test_export_credit_is_below_retail_and_5cp_masks_event_hours():
    hours = np.arange(0.0, 24.0, 0.25)
    tariff = build_tariff_series("pepco", hours, season="summer", five_cp_hours=(16.0, 18.0))
    assert np.all(tariff.export_usd_per_kwh < tariff.import_usd_per_kwh)
    assert tariff.five_cp_mask[int(16.0 / 0.25)]
    assert not tariff.five_cp_mask[int(12.0 / 0.25)]
    assert np.any(tariff.effective_import_usd_per_kwh > tariff.import_usd_per_kwh)
    assert tariff.demand_usd_per_kw > 0
