"""Maryland utility rate, net-metering, and community-energy tariff model.

Rates are representative modeled values for planning and simulation. They follow
published Maryland PSC / utility structures (Pepco, BGE, Delmarva, Potomac Edison,
SMECO) including time-of-use periods, commodity vs retail net-excess credits, and
community solar bill credits. They are not a substitute for a live tariff filing.
"""

from datetime import datetime, date, timedelta
from copy import deepcopy


# Federal holidays commonly treated as off-peak by Maryland IOUs.
def _nth_weekday(year, month, weekday, n):
    first = date(year, month, 1)
    offset = (weekday - first.weekday()) % 7
    return first + timedelta(days=offset + 7 * (n - 1))


def _last_weekday(year, month, weekday):
    if month == 12:
        last = date(year, 12, 31)
    else:
        last = date(year, month + 1, 1) - timedelta(days=1)
    offset = (last.weekday() - weekday) % 7
    return last - timedelta(days=offset)


def maryland_utility_holidays(year):
    """Return observed Maryland utility off-peak holidays for a calendar year."""
    holidays = {
        date(year, 1, 1),  # New Year's Day
        _nth_weekday(year, 2, 0, 3),  # Presidents Day (3rd Monday Feb)
        _last_weekday(year, 5, 0),  # Memorial Day
        date(year, 7, 4),
        _nth_weekday(year, 9, 0, 1),  # Labor Day
        _nth_weekday(year, 11, 3, 4),  # Thanksgiving
        date(year, 12, 25),
    }
    observed = set()
    for holiday in holidays:
        observed.add(holiday)
        if holiday.weekday() == 6:  # Sunday -> Monday observed
            observed.add(holiday + timedelta(days=1))
    return observed


UTILITIES = {
    'pepco': {
        'id': 'pepco',
        'name': 'Pepco',
        'parent': 'Exelon',
        'territory': "Montgomery County and Prince George's County, Maryland",
        'default_counties': ['Montgomery', "Prince George's"],
        'net_metering_eligible': True,
        'community_solar_eligible': True,
        'indefinite_accrual_available': True,  # SB 143 / Net Metering Flexibility Act
        'residential_flat_usd_per_kwh': {'summer': 0.22, 'winter': 0.19},
        'residential_tou_usd_per_kwh': {
            'summer_on_peak': 0.41,
            'summer_off_peak': 0.18,
            'winter_on_peak': 0.31,
            'winter_off_peak': 0.16,
        },
        'commodity_usd_per_kwh': {'summer': 0.1085, 'winter': 0.1057},
        'commercial_usd_per_kwh': {'summer': 0.168, 'winter': 0.142},
        'commercial_demand_usd_per_kw': {'summer': 12.40, 'winter': 8.75},
        'customer_charge_usd': 8.44,
        'tou_periods': {
            'summer_on_peak_hours': [14, 15, 16, 17, 18],  # 2 p.m. to 7 p.m.
            'winter_on_peak_hours': [6, 7, 8, 17, 18, 19, 20],  # 6-9 a.m. and 5-9 p.m.
        },
    },
    'bge': {
        'id': 'bge',
        'name': 'Baltimore Gas and Electric',
        'parent': 'Exelon',
        'territory': 'Baltimore City and central Maryland',
        'default_counties': ['Baltimore', 'Baltimore City', 'Anne Arundel', 'Howard'],
        'net_metering_eligible': True,
        'community_solar_eligible': True,
        'indefinite_accrual_available': True,
        'residential_flat_usd_per_kwh': {'summer': 0.17, 'winter': 0.17},
        'residential_tou_usd_per_kwh': {
            'summer_on_peak': 0.36,
            'summer_off_peak': 0.11,
            'winter_on_peak': 0.36,
            'winter_off_peak': 0.11,
        },
        'commodity_usd_per_kwh': {'summer': 0.098, 'winter': 0.094},
        'commercial_usd_per_kwh': {'summer': 0.155, 'winter': 0.138},
        'commercial_demand_usd_per_kw': {'summer': 11.80, 'winter': 8.20},
        'customer_charge_usd': 10.00,
        'tou_periods': {
            'summer_on_peak_hours': [15, 16, 17, 18, 19],  # 3 p.m. to 8 p.m.
            'winter_on_peak_hours': [6, 7, 8, 17, 18, 19, 20],
        },
    },
    'delmarva': {
        'id': 'delmarva',
        'name': 'Delmarva Power',
        'parent': 'Exelon',
        'territory': 'Eastern Shore of Maryland',
        'default_counties': ['Wicomico', 'Worcester', 'Somerset', "Queen Anne's"],
        'net_metering_eligible': True,
        'community_solar_eligible': True,
        'indefinite_accrual_available': True,
        'residential_flat_usd_per_kwh': {'summer': 0.18, 'winter': 0.16},
        'residential_tou_usd_per_kwh': {
            'summer_on_peak': 0.34,
            'summer_off_peak': 0.14,
            'winter_on_peak': 0.29,
            'winter_off_peak': 0.13,
        },
        'commodity_usd_per_kwh': {'summer': 0.101, 'winter': 0.097},
        'commercial_usd_per_kwh': {'summer': 0.149, 'winter': 0.133},
        'commercial_demand_usd_per_kw': {'summer': 10.90, 'winter': 7.80},
        'customer_charge_usd': 9.20,
        'tou_periods': {
            'summer_on_peak_hours': [14, 15, 16, 17, 18],
            'winter_on_peak_hours': [6, 7, 8, 17, 18, 19, 20],
        },
    },
    'potomac_edison': {
        'id': 'potomac_edison',
        'name': 'Potomac Edison',
        'parent': 'FirstEnergy',
        'territory': 'Western Maryland',
        'default_counties': ['Frederick', 'Washington', 'Allegany', 'Garrett'],
        'net_metering_eligible': True,
        'community_solar_eligible': True,
        'indefinite_accrual_available': True,
        'residential_flat_usd_per_kwh': {'summer': 0.16, 'winter': 0.15},
        'residential_tou_usd_per_kwh': {
            'summer_on_peak': 0.30,
            'summer_off_peak': 0.12,
            'winter_on_peak': 0.26,
            'winter_off_peak': 0.12,
        },
        'commodity_usd_per_kwh': {'summer': 0.092, 'winter': 0.089},
        'commercial_usd_per_kwh': {'summer': 0.141, 'winter': 0.128},
        'commercial_demand_usd_per_kw': {'summer': 10.10, 'winter': 7.40},
        'customer_charge_usd': 8.00,
        'tou_periods': {
            'summer_on_peak_hours': [14, 15, 16, 17, 18],
            'winter_on_peak_hours': [6, 7, 8, 17, 18, 19, 20],
        },
    },
    'smeco': {
        'id': 'smeco',
        'name': 'Southern Maryland Electric Cooperative',
        'parent': 'SMECO',
        'territory': 'Southern Maryland',
        'default_counties': ["Charles", "St. Mary's", 'Calvert', 'Prince George\'s south'],
        'net_metering_eligible': True,
        'community_solar_eligible': True,
        'indefinite_accrual_available': False,  # cooperatives follow monthly COMAR option
        'residential_flat_usd_per_kwh': {'summer': 0.155, 'winter': 0.145},
        'residential_tou_usd_per_kwh': {
            'summer_on_peak': 0.28,
            'summer_off_peak': 0.12,
            'winter_on_peak': 0.24,
            'winter_off_peak': 0.12,
        },
        'commodity_usd_per_kwh': {'summer': 0.090, 'winter': 0.087},
        'commercial_usd_per_kwh': {'summer': 0.136, 'winter': 0.124},
        'commercial_demand_usd_per_kw': {'summer': 9.60, 'winter': 7.10},
        'customer_charge_usd': 14.50,
        'tou_periods': {
            'summer_on_peak_hours': [14, 15, 16, 17, 18],
            'winter_on_peak_hours': [6, 7, 8, 17, 18, 19, 20],
        },
    },
}

# Default community-share price sits between commodity credit and retail so both
# the host building and neighboring homes capture Maryland community-energy savings.
DEFAULT_COMMUNITY_SHARE_USD_PER_KWH = 0.12
MARYLAND_NET_METERING_CAP_KW = 2000  # COMAR / PSC eligible customer-generator cap


def get_utility(utility_id):
    key = (utility_id or 'pepco').lower().replace(' ', '_').replace('-', '_')
    aliases = {
        'baltimore_gas_and_electric': 'bge',
        'bge': 'bge',
        'pepco': 'pepco',
        'delmarva_power': 'delmarva',
        'dpl': 'delmarva',
        'potomac_edison': 'potomac_edison',
        'firstenergy': 'potomac_edison',
        'smeco': 'smeco',
        'southern_maryland_electric_cooperative': 'smeco',
    }
    resolved = aliases.get(key, key)
    if resolved not in UTILITIES:
        raise ValueError(f'Unknown Maryland utility: {utility_id}')
    return deepcopy(UTILITIES[resolved])


def list_utilities():
    return [get_utility(uid) for uid in UTILITIES]


def season_for(dt):
    """Maryland IOU summer billing months are June through September."""
    month = dt.month if hasattr(dt, 'month') else dt
    return 'summer' if month in (6, 7, 8, 9) else 'winter'


def is_weekend_or_holiday(dt):
    if dt.weekday() >= 5:
        return True
    return dt.date() in maryland_utility_holidays(dt.year)


def tou_period(dt, utility_id='pepco'):
    """Return on_peak or off_peak for a Maryland timestamp."""
    utility = get_utility(utility_id)
    if is_weekend_or_holiday(dt):
        return 'off_peak'
    season = season_for(dt)
    hours = utility['tou_periods'][f'{season}_on_peak_hours']
    return 'on_peak' if dt.hour in hours else 'off_peak'


def retail_rate(dt, utility_id='pepco', rate_class='residential_tou'):
    """Return the modeled retail energy rate in USD/kWh."""
    utility = get_utility(utility_id)
    season = season_for(dt)
    if rate_class == 'residential_flat':
        return utility['residential_flat_usd_per_kwh'][season]
    if rate_class == 'commercial':
        return utility['commercial_usd_per_kwh'][season]
    period = tou_period(dt, utility_id)
    return utility['residential_tou_usd_per_kwh'][f'{season}_{period}']


def commodity_rate(dt, utility_id='pepco'):
    """COMAR 20.50.10 net-excess generation is credited at the commodity portion."""
    utility = get_utility(utility_id)
    return utility['commodity_usd_per_kwh'][season_for(dt)]


def demand_charge_rate(dt, utility_id='pepco'):
    utility = get_utility(utility_id)
    return utility['commercial_demand_usd_per_kw'][season_for(dt)]


def net_metering_credit_rate(dt, utility_id='pepco', accrual_method='annual_payout'):
    """Credit applied to exported kWh.

    annual_payout: default IOU treatment — unused excess paid each April at the
    12-month average commodity rate (COMAR 20.50.10.05).
    indefinite_accrual: SB 143 option — banked kWh later offset retail usage.
    monthly_cooperative: SMECO-style monthly commodity payout.
    """
    if accrual_method == 'indefinite_accrual':
        return retail_rate(dt, utility_id, 'residential_tou')
    return commodity_rate(dt, utility_id)


def community_solar_credit_rate(dt, utility_id='pepco'):
    """Maryland CSEGS subscriber credits follow the commodity/generation rate."""
    return commodity_rate(dt, utility_id)


def price_interval(
    dt,
    utility_id,
    import_kwh,
    export_kwh,
    community_export_kwh=0.0,
    community_import_kwh=0.0,
    rate_class='commercial',
    accrual_method='annual_payout',
    community_share_rate=DEFAULT_COMMUNITY_SHARE_USD_PER_KWH,
):
    """Price one interval of grid and community-share energy."""
    retail = retail_rate(dt, utility_id, rate_class)
    neighbor_retail = retail_rate(dt, utility_id, 'residential_tou')
    nm_rate = net_metering_credit_rate(dt, utility_id, accrual_method)
    import_cost = max(0.0, import_kwh) * retail
    export_credit = max(0.0, export_kwh) * nm_rate
    community_export_revenue = max(0.0, community_export_kwh) * community_share_rate
    community_import_cost = max(0.0, community_import_kwh) * community_share_rate
    neighbor_avoided_retail = max(0.0, community_import_kwh) * neighbor_retail
    neighbor_savings = neighbor_avoided_retail - community_import_cost
    return {
        'retail_rate_usd_per_kwh': round(retail, 5),
        'neighbor_retail_rate_usd_per_kwh': round(neighbor_retail, 5),
        'net_metering_credit_usd_per_kwh': round(nm_rate, 5),
        'community_share_rate_usd_per_kwh': round(community_share_rate, 5),
        'grid_import_cost_usd': round(import_cost, 4),
        'net_metering_credit_usd': round(export_credit, 4),
        'community_export_revenue_usd': round(community_export_revenue, 4),
        'community_import_cost_usd': round(community_import_cost, 4),
        'neighbor_savings_usd': round(neighbor_savings, 4),
        'host_net_cost_usd': round(import_cost - export_credit - community_export_revenue, 4),
        'tou_period': tou_period(dt, utility_id),
        'season': season_for(dt),
    }


def baseline_grid_cost(dt, utility_id, building_kwh, neighborhood_kwh):
    """Cost if the building and neighbors bought every kWh from the utility."""
    building_rate = retail_rate(dt, utility_id, 'commercial')
    neighbor_rate = retail_rate(dt, utility_id, 'residential_tou')
    return {
        'building_cost_usd': round(building_kwh * building_rate, 4),
        'neighborhood_cost_usd': round(neighborhood_kwh * neighbor_rate, 4),
        'total_cost_usd': round(building_kwh * building_rate + neighborhood_kwh * neighbor_rate, 4),
        'building_rate_usd_per_kwh': building_rate,
        'neighborhood_rate_usd_per_kwh': neighbor_rate,
    }


def parse_timestamp(value):
    if isinstance(value, datetime):
        return value
    if not value:
        return datetime.now()
    text = str(value).replace('Z', '+00:00')
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as exc:
        raise ValueError(f'Invalid timestamp: {value}') from exc
    if parsed.tzinfo is not None:
        parsed = parsed.replace(tzinfo=None)
    return parsed
