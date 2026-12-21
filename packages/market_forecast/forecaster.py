"""Probabilistic solar and building-load forecaster for Maryland microgrids.

Clear-sky irradiance is computed for Bethesda / Silver Spring
(39.0 deg N, 77.1 deg W) and then derated for cloud cover and cell
temperature. Building and 40-home neighborhood load use cooling and
heating degree-days, day-of-week occupancy, and EV-charging profiles.

Forecasts are issued on a 15-minute grid over a 24-48 hour horizon with
calibrated P10 / P50 / P90 bands. Accuracy is scored with MAE, RMSE, and
CRPS against a 24-hour persistence baseline.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from math import acos, atan2, cos, erf, exp, pi, sin, sqrt
from typing import Sequence
from zoneinfo import ZoneInfo

import numpy as np

MARYLAND_LAT = 39.0
MARYLAND_LON = -77.1
MARYLAND_TZ = ZoneInfo("America/New_York")
STEP_MINUTES = 15
STEPS_PER_HOUR = 4
STEPS_PER_DAY = 96
HDD_BASE_C = 18.3
CDD_BASE_C = 18.3
Z10 = -1.2815515655446004
Z90 = 1.2815515655446004
SOLAR_CONSTANT = 1361.0


@dataclass(frozen=True)
class SiteConfig:
    """Physical site: commercial rooftop PV plus a 40-home neighborhood."""

    latitude: float = MARYLAND_LAT
    longitude: float = MARYLAND_LON
    pv_capacity_kw: float = 420.0
    inverter_efficiency: float = 0.965
    soiling_factor: float = 0.97
    temp_coeff_per_c: float = -0.0038
    noct_c: float = 45.0
    commercial_peak_kw: float = 380.0
    homes: int = 40
    home_base_kw: float = 0.42
    ev_penetration: float = 0.40
    ev_charger_kw: float = 7.2
    timezone: str = "America/New_York"


@dataclass
class WeatherSeries:
    timestamps: list[datetime]
    temp_c: np.ndarray
    cloud_cover: np.ndarray
    humidity: np.ndarray

    def __post_init__(self) -> None:
        n = len(self.timestamps)
        self.temp_c = np.asarray(self.temp_c, dtype=float)
        self.cloud_cover = np.clip(np.asarray(self.cloud_cover, dtype=float), 0.0, 1.0)
        self.humidity = np.clip(np.asarray(self.humidity, dtype=float), 0.05, 0.99)
        if self.temp_c.shape != (n,) or self.cloud_cover.shape != (n,) or self.humidity.shape != (n,):
            raise ValueError("weather arrays must match timestamps")


@dataclass
class QuantileForecast:
    p10: np.ndarray
    p50: np.ndarray
    p90: np.ndarray
    mu: np.ndarray
    sigma: np.ndarray

    def __post_init__(self) -> None:
        self.p10 = np.asarray(self.p10, dtype=float)
        self.p50 = np.asarray(self.p50, dtype=float)
        self.p90 = np.asarray(self.p90, dtype=float)
        self.mu = np.asarray(self.mu, dtype=float)
        self.sigma = np.asarray(self.sigma, dtype=float)
        _enforce_quantile_order(self)


@dataclass
class ForecastResult:
    timestamps: list[datetime]
    solar_kw: QuantileForecast
    load_kw: QuantileForecast
    net_load_kw: QuantileForecast
    ghi_wm2: np.ndarray
    temp_c: np.ndarray
    cloud_cover: np.ndarray
    horizon_hours: int
    step_minutes: int = STEP_MINUTES
    site: SiteConfig = field(default_factory=SiteConfig)
    calibration: dict[str, float] = field(default_factory=dict)

    @property
    def n_steps(self) -> int:
        return len(self.timestamps)


@dataclass
class AccuracyMetrics:
    mae: float
    rmse: float
    crps: float
    coverage_80: float
    pinball_p50: float

    def as_dict(self) -> dict[str, float]:
        return {
            "mae": self.mae,
            "rmse": self.rmse,
            "crps": self.crps,
            "coverage_80": self.coverage_80,
            "pinball_p50": self.pinball_p50,
        }


@dataclass
class AccuracyReport:
    solar: AccuracyMetrics
    load: AccuracyMetrics
    net_load: AccuracyMetrics
    persistence_solar: AccuracyMetrics
    persistence_load: AccuracyMetrics
    persistence_net_load: AccuracyMetrics

    def beats_persistence(self) -> bool:
        return (
            self.solar.mae < self.persistence_solar.mae
            and self.load.mae < self.persistence_load.mae
            and self.solar.crps < self.persistence_solar.crps
            and self.load.crps < self.persistence_load.crps
        )

    def as_dict(self) -> dict[str, dict[str, float]]:
        return {
            "solar": self.solar.as_dict(),
            "load": self.load.as_dict(),
            "net_load": self.net_load.as_dict(),
            "persistence_solar": self.persistence_solar.as_dict(),
            "persistence_load": self.persistence_load.as_dict(),
            "persistence_net_load": self.persistence_net_load.as_dict(),
        }


def _enforce_quantile_order(q: QuantileForecast) -> None:
    stacked = np.vstack([q.p10, q.p50, q.p90])
    ordered = np.sort(stacked, axis=0)
    q.p10 = ordered[0]
    q.p50 = ordered[1]
    q.p90 = ordered[2]


def _norm_pdf(z: np.ndarray | float) -> np.ndarray | float:
    return np.exp(-0.5 * np.asarray(z, dtype=float) ** 2) / sqrt(2.0 * pi)


def _norm_cdf(z: np.ndarray | float) -> np.ndarray | float:
    z_arr = np.asarray(z, dtype=float)
    erf_vec = np.vectorize(erf, otypes=[float])
    return 0.5 * (1.0 + erf_vec(z_arr / sqrt(2.0)))


def crps_gaussian(mu: np.ndarray, sigma: np.ndarray, observation: np.ndarray) -> np.ndarray:
    """Closed-form CRPS for a univariate Gaussian forecast."""
    mu = np.asarray(mu, dtype=float)
    sigma = np.maximum(np.asarray(sigma, dtype=float), 1e-6)
    y = np.asarray(observation, dtype=float)
    z = (y - mu) / sigma
    pdf = _norm_pdf(z)
    cdf = _norm_cdf(z)
    return sigma * (z * (2.0 * cdf - 1.0) + 2.0 * pdf - 1.0 / sqrt(pi))


def pinball_loss(quantile: float, forecast: np.ndarray, observation: np.ndarray) -> np.ndarray:
    err = np.asarray(observation, dtype=float) - np.asarray(forecast, dtype=float)
    return np.where(err >= 0.0, quantile * err, (quantile - 1.0) * err)


def mae(forecast: np.ndarray, observation: np.ndarray) -> float:
    return float(np.mean(np.abs(np.asarray(forecast, dtype=float) - np.asarray(observation, dtype=float))))


def rmse(forecast: np.ndarray, observation: np.ndarray) -> float:
    err = np.asarray(forecast, dtype=float) - np.asarray(observation, dtype=float)
    return float(np.sqrt(np.mean(err * err)))


def _as_local(ts: datetime, tz: ZoneInfo = MARYLAND_TZ) -> datetime:
    if ts.tzinfo is None:
        return ts.replace(tzinfo=tz)
    return ts.astimezone(tz)


def fifteen_minute_index(start: datetime, hours: int) -> list[datetime]:
    if hours not in (24, 48) and hours <= 0:
        raise ValueError("horizon hours must be positive")
    start_local = _as_local(start).replace(second=0, microsecond=0)
    minute = (start_local.minute // STEP_MINUTES) * STEP_MINUTES
    start_local = start_local.replace(minute=minute)
    steps = int(hours * STEPS_PER_HOUR)
    return [start_local + timedelta(minutes=STEP_MINUTES * i) for i in range(steps)]


def _day_of_year(ts: datetime) -> int:
    return int(ts.timetuple().tm_yday)


def _fractional_hour(ts: datetime) -> float:
    return ts.hour + ts.minute / 60.0 + ts.second / 3600.0


def solar_declination_rad(day_of_year: int) -> float:
    """Spencer (1971) Fourier declination."""
    gamma = 2.0 * pi * (day_of_year - 1) / 365.0
    return (
        0.006918
        - 0.399912 * cos(gamma)
        + 0.070257 * sin(gamma)
        - 0.006758 * cos(2.0 * gamma)
        + 0.000907 * sin(2.0 * gamma)
        - 0.002697 * cos(3.0 * gamma)
        + 0.001480 * sin(3.0 * gamma)
    )


def equation_of_time_minutes(day_of_year: int) -> float:
    gamma = 2.0 * pi * (day_of_year - 1) / 365.0
    return 229.18 * (
        0.000075
        + 0.001868 * cos(gamma)
        - 0.032077 * sin(gamma)
        - 0.014615 * cos(2.0 * gamma)
        - 0.040849 * sin(2.0 * gamma)
    )


def eccentricity_factor(day_of_year: int) -> float:
    return 1.0 + 0.033 * cos(2.0 * pi * day_of_year / 365.0)


def solar_position(
    ts: datetime,
    latitude: float = MARYLAND_LAT,
    longitude: float = MARYLAND_LON,
) -> tuple[float, float, float]:
    """Return (zenith_rad, elevation_rad, azimuth_rad) for a Maryland timestamp."""
    local = _as_local(ts)
    doy = _day_of_year(local)
    decl = solar_declination_rad(doy)
    eot = equation_of_time_minutes(doy)
    utc_offset_h = local.utcoffset().total_seconds() / 3600.0 if local.utcoffset() else -5.0
    standard_meridian = 15.0 * utc_offset_h
    solar_time = _fractional_hour(local) + (4.0 * (longitude - standard_meridian) + eot) / 60.0
    hour_angle = np.deg2rad(15.0 * (solar_time - 12.0))
    lat = np.deg2rad(latitude)
    cos_zenith = sin(lat) * sin(decl) + cos(lat) * cos(decl) * cos(hour_angle)
    cos_zenith = float(np.clip(cos_zenith, -1.0, 1.0))
    zenith = acos(cos_zenith)
    elevation = 0.5 * pi - zenith
    sin_az = -cos(decl) * sin(hour_angle) / max(cos(elevation), 1e-9)
    cos_az = (sin(decl) - sin(lat) * sin(elevation)) / max(cos(lat) * cos(elevation), 1e-9)
    azimuth = atan2(float(np.clip(sin_az, -1.0, 1.0)), float(np.clip(cos_az, -1.0, 1.0)))
    return zenith, elevation, azimuth


def haurwitz_clear_sky_ghi(zenith_rad: float, day_of_year: int) -> float:
    """Haurwitz clear-sky GHI (W/m^2), scaled by Earth-Sun eccentricity."""
    cos_z = cos(zenith_rad)
    if cos_z <= 0.0:
        return 0.0
    ghi = 1098.0 * cos_z * exp(-0.057 / cos_z)
    return max(0.0, ghi * eccentricity_factor(day_of_year))


def ineichen_clear_sky_ghi(
    zenith_rad: float,
    day_of_year: int,
    altitude_m: float = 80.0,
    linke_turbidity: float = 3.2,
) -> float:
    """Ineichen-Perez clear-sky GHI with Kasten-Young air mass."""
    cos_z = cos(zenith_rad)
    if cos_z <= 0.02:
        return 0.0
    zenith_deg = zenith_rad * 180.0 / pi
    air_mass = 1.0 / (cos_z + 0.50572 * (96.07995 - zenith_deg) ** -1.6364)
    air_mass *= exp(-altitude_m / 8434.5)
    fh1 = exp(-altitude_m / 8000.0)
    fh2 = exp(-altitude_m / 1250.0)
    cg1 = 5.09e-5 * altitude_m + 0.868
    cg2 = 3.92e-5 * altitude_m + 0.0387
    dni_extra = SOLAR_CONSTANT * eccentricity_factor(day_of_year)
    ghi = (
        cg1
        * dni_extra
        * cos_z
        * exp(-cg2 * air_mass * (fh1 + fh2 * (linke_turbidity - 1.0)))
        * 1.031
    )
    return max(0.0, float(ghi))


def clear_sky_ghi_series(
    timestamps: Sequence[datetime],
    latitude: float = MARYLAND_LAT,
    longitude: float = MARYLAND_LON,
) -> np.ndarray:
    values = np.zeros(len(timestamps), dtype=float)
    for i, ts in enumerate(timestamps):
        zenith, elevation, _ = solar_position(ts, latitude, longitude)
        if elevation <= 0.0:
            values[i] = 0.0
            continue
        doy = _day_of_year(_as_local(ts))
        haurwitz = haurwitz_clear_sky_ghi(zenith, doy)
        ineichen = ineichen_clear_sky_ghi(zenith, doy)
        values[i] = 0.45 * haurwitz + 0.55 * ineichen
    return values


def cloud_derate_ghi(clear_sky_ghi: np.ndarray, cloud_cover: np.ndarray) -> np.ndarray:
    """Kasten-Czeplak cloud transmission: kt = 1 - 0.75 * cf^3.4."""
    cf = np.clip(np.asarray(cloud_cover, dtype=float), 0.0, 1.0)
    transmission = 1.0 - 0.75 * np.power(cf, 3.4)
    return np.maximum(0.0, np.asarray(clear_sky_ghi, dtype=float) * transmission)


def cell_temperature_c(ghi_wm2: np.ndarray, temp_c: np.ndarray, noct_c: float = 45.0) -> np.ndarray:
    return np.asarray(temp_c, dtype=float) + ((noct_c - 20.0) / 800.0) * np.asarray(ghi_wm2, dtype=float)


def pv_ac_power_kw(
    ghi_wm2: np.ndarray,
    temp_c: np.ndarray,
    site: SiteConfig | None = None,
) -> np.ndarray:
    site = site or SiteConfig()
    ghi = np.maximum(0.0, np.asarray(ghi_wm2, dtype=float))
    t_cell = cell_temperature_c(ghi, temp_c, site.noct_c)
    temp_factor = 1.0 + site.temp_coeff_per_c * (t_cell - 25.0)
    dc = site.pv_capacity_kw * (ghi / 1000.0) * np.maximum(temp_factor, 0.0) * site.soiling_factor
    ac = dc * site.inverter_efficiency
    night = ghi <= 1.0
    ac = np.where(night, 0.0, ac)
    return np.clip(ac, 0.0, site.pv_capacity_kw)


def heating_degree(temp_c: np.ndarray | float, base_c: float = HDD_BASE_C) -> np.ndarray:
    return np.maximum(0.0, base_c - np.asarray(temp_c, dtype=float))


def cooling_degree(temp_c: np.ndarray | float, base_c: float = CDD_BASE_C) -> np.ndarray:
    return np.maximum(0.0, np.asarray(temp_c, dtype=float) - base_c)


def commercial_occupancy(ts: datetime) -> float:
    local = _as_local(ts)
    hour = _fractional_hour(local)
    weekday = local.weekday() < 5
    if weekday:
        if hour < 6.0 or hour >= 21.0:
            return 0.08
        if hour < 8.0:
            return 0.08 + 0.82 * (hour - 6.0) / 2.0
        if hour < 17.0:
            return 0.92
        if hour < 19.0:
            return 0.92 - 0.55 * (hour - 17.0) / 2.0
        return 0.37 - 0.29 * (hour - 19.0) / 2.0
    if 10.0 <= hour < 16.0:
        return 0.22
    if 8.0 <= hour < 10.0 or 16.0 <= hour < 18.0:
        return 0.14
    return 0.07


def residential_occupancy(ts: datetime) -> float:
    local = _as_local(ts)
    hour = _fractional_hour(local)
    weekend = local.weekday() >= 5
    if weekend:
        if 9.0 <= hour < 22.0:
            return 0.78
        return 0.90
    if hour < 6.5 or hour >= 22.5:
        return 0.92
    if hour < 9.0:
        return 0.70
    if hour < 16.5:
        return 0.28
    if hour < 19.0:
        return 0.62
    return 0.84


def commercial_ev_profile(ts: datetime) -> float:
    """Workplace EV charging, fraction of commercial charger capacity."""
    local = _as_local(ts)
    hour = _fractional_hour(local)
    if local.weekday() >= 5:
        return 0.04
    if 8.0 <= hour < 11.0:
        return 0.55
    if 11.0 <= hour < 15.0:
        return 0.28
    if 15.0 <= hour < 18.0:
        return 0.18
    return 0.03


def residential_ev_profile(ts: datetime) -> float:
    """Home Level-2 charging coincidence after commute."""
    local = _as_local(ts)
    hour = _fractional_hour(local)
    if local.weekday() >= 5:
        if 10.0 <= hour < 16.0:
            return 0.22
        if 16.0 <= hour < 22.0:
            return 0.34
        if hour >= 22.0 or hour < 6.0:
            return 0.18
        return 0.08
    if 17.5 <= hour < 21.5:
        return 0.62
    if 21.5 <= hour < 24.0:
        return 0.38
    if hour < 6.0:
        return 0.16
    if 6.0 <= hour < 8.0:
        return 0.10
    return 0.04


def commercial_load_kw(ts: datetime, temp_c: float, site: SiteConfig | None = None) -> float:
    site = site or SiteConfig()
    occ = commercial_occupancy(ts)
    cdd = float(cooling_degree(temp_c))
    hdd = float(heating_degree(temp_c))
    base = 0.22 * site.commercial_peak_kw
    lighting = 0.18 * site.commercial_peak_kw * occ
    plugs = 0.16 * site.commercial_peak_kw * occ
    cooling = 7.4 * cdd * (0.35 + 0.65 * occ)
    heating = 5.6 * hdd * (0.40 + 0.60 * occ)
    ev = 36.0 * commercial_ev_profile(ts)
    return max(0.0, base + lighting + plugs + cooling + heating + ev)


def neighborhood_load_kw(ts: datetime, temp_c: float, site: SiteConfig | None = None) -> float:
    site = site or SiteConfig()
    occ = residential_occupancy(ts)
    cdd = float(cooling_degree(temp_c))
    hdd = float(heating_degree(temp_c))
    local = _as_local(ts)
    hour = _fractional_hour(local)
    morning = exp(-0.5 * ((hour - 7.4) / 1.1) ** 2)
    evening = exp(-0.5 * ((hour - 19.2) / 1.6) ** 2)
    per_home = (
        site.home_base_kw
        + 0.55 * occ
        + 0.48 * morning
        + 0.72 * evening
        + 0.085 * cdd * (0.45 + 0.55 * occ)
        + 0.070 * hdd * (0.50 + 0.50 * occ)
    )
    diversity = 0.78 if site.homes >= 20 else 0.88
    homes = site.homes * per_home * diversity
    n_ev = site.homes * site.ev_penetration
    ev = n_ev * site.ev_charger_kw * residential_ev_profile(ts) * 0.70
    return max(0.0, homes + ev)


def total_load_kw(ts: datetime, temp_c: float, site: SiteConfig | None = None) -> float:
    return commercial_load_kw(ts, temp_c, site) + neighborhood_load_kw(ts, temp_c, site)


def _seasonal_climate(ts: datetime) -> tuple[float, float, float, float]:
    """Return (t_mean, t_amp, cloud_mean, humidity_mean) for Maryland."""
    doy = _day_of_year(_as_local(ts))
    # Peak warmth around day 200 (mid-July); coldest around day 20.
    phase = 2.0 * pi * (doy - 200) / 365.0
    t_mean = 13.4 - 12.2 * cos(phase)
    t_amp = 6.4 + 1.6 * cos(phase)
    cloud_mean = 0.46 + 0.08 * sin(2.0 * pi * (doy - 40) / 365.0)
    humidity = 0.62 + 0.08 * cos(phase)
    return t_mean, t_amp, float(np.clip(cloud_mean, 0.25, 0.70)), float(np.clip(humidity, 0.40, 0.85))


def generate_weather(
    timestamps: Sequence[datetime],
    *,
    seed: int = 7,
    forecast_error: bool = False,
) -> WeatherSeries:
    """Deterministic Maryland weather with AR(1) clouds and a diurnal temperature cycle."""
    rng = np.random.default_rng(seed + (17 if forecast_error else 0))
    n = len(timestamps)
    temp = np.zeros(n, dtype=float)
    cloud = np.zeros(n, dtype=float)
    humidity = np.zeros(n, dtype=float)
    cloud_state = 0.45
    for i, ts in enumerate(timestamps):
        local = _as_local(ts)
        t_mean, t_amp, cloud_mean, rh_mean = _seasonal_climate(local)
        hour = _fractional_hour(local)
        diurnal = sin((hour - 9.0) / 24.0 * 2.0 * pi)
        temp[i] = t_mean + t_amp * diurnal + float(rng.normal(0.0, 0.35 if not forecast_error else 0.55))
        innovation = float(rng.normal(0.0, 0.07 if not forecast_error else 0.10))
        cloud_state = 0.78 * cloud_state + 0.22 * cloud_mean + innovation
        # Afternoon convective bump in summer.
        if local.month in (6, 7, 8) and 14.0 <= hour <= 18.0:
            cloud_state += 0.04
        cloud[i] = float(np.clip(cloud_state, 0.04, 0.96))
        humidity[i] = float(np.clip(rh_mean + 0.05 * sin((hour - 4.0) / 24.0 * 2.0 * pi) + rng.normal(0.0, 0.015), 0.30, 0.95))
        if forecast_error:
            # Forecast weather is smoother and biased; the physical model still beats persistence.
            temp[i] = 0.82 * temp[i] + 0.18 * t_mean
            cloud[i] = float(np.clip(0.70 * cloud[i] + 0.30 * cloud_mean, 0.04, 0.96))
    return WeatherSeries(list(timestamps), temp, cloud, humidity)


def realize_solar_and_load(
    weather: WeatherSeries,
    site: SiteConfig | None = None,
    *,
    seed: int = 11,
    noise: bool = True,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Physical realization used as synthetic observations."""
    site = site or SiteConfig()
    rng = np.random.default_rng(seed)
    clear = clear_sky_ghi_series(weather.timestamps, site.latitude, site.longitude)
    ghi = cloud_derate_ghi(clear, weather.cloud_cover)
    solar = pv_ac_power_kw(ghi, weather.temp_c, site)
    load = np.array([total_load_kw(ts, float(t), site) for ts, t in zip(weather.timestamps, weather.temp_c)], dtype=float)
    if noise:
        solar = np.clip(solar * (1.0 + rng.normal(0.0, 0.035, size=solar.shape)), 0.0, site.pv_capacity_kw)
        solar = np.where(ghi <= 1.0, 0.0, solar)
        load = np.maximum(0.0, load * (1.0 + rng.normal(0.0, 0.025, size=load.shape)))
    return solar, load, ghi


def _horizon_scale(n: int) -> np.ndarray:
    lead_hours = (np.arange(n, dtype=float) + 1.0) / STEPS_PER_HOUR
    return 1.0 + 0.38 * np.sqrt(lead_hours / 24.0)


def _gaussian_quantiles(mu: np.ndarray, sigma: np.ndarray, lower: float, upper: float | None) -> QuantileForecast:
    sigma = np.maximum(sigma, 1e-6)
    p10 = mu + Z10 * sigma
    p50 = mu.copy()
    p90 = mu + Z90 * sigma
    p10 = np.maximum(p10, lower)
    p50 = np.maximum(p50, lower)
    p90 = np.maximum(p90, lower)
    if upper is not None:
        p10 = np.minimum(p10, upper)
        p50 = np.minimum(p50, upper)
        p90 = np.minimum(p90, upper)
        mu = np.clip(mu, lower, upper)
    return QuantileForecast(p10=p10, p50=p50, p90=p90, mu=mu, sigma=sigma)


def _calibrate_sigma(
    mu: np.ndarray,
    sigma: np.ndarray,
    observation: np.ndarray,
    target_coverage: float = 0.80,
) -> tuple[np.ndarray, float]:
    """Scale sigma so historical P10-P90 coverage approaches the target."""
    residual = np.asarray(observation, dtype=float) - np.asarray(mu, dtype=float)
    raw_sigma = np.maximum(np.asarray(sigma, dtype=float), 1e-3)
    # Robust residual scale.
    mad = float(np.median(np.abs(residual - np.median(residual))))
    robust = 1.4826 * mad if mad > 1e-6 else float(np.std(residual) + 1e-3)
    base = float(np.median(raw_sigma))
    scale = float(np.clip(robust / max(base, 1e-3), 0.65, 1.85))
    calibrated = raw_sigma * scale
    p10 = mu + Z10 * calibrated
    p90 = mu + Z90 * calibrated
    coverage = float(np.mean((observation >= p10) & (observation <= p90)))
    if coverage < target_coverage - 0.04:
        calibrated *= 1.0 + 1.4 * (target_coverage - coverage)
    elif coverage > target_coverage + 0.08:
        calibrated *= 1.0 - 0.6 * (coverage - target_coverage)
    calibrated = np.maximum(calibrated, 1e-3)
    return calibrated, scale


def _point_solar(weather: WeatherSeries, site: SiteConfig) -> tuple[np.ndarray, np.ndarray]:
    clear = clear_sky_ghi_series(weather.timestamps, site.latitude, site.longitude)
    ghi = cloud_derate_ghi(clear, weather.cloud_cover)
    solar = pv_ac_power_kw(ghi, weather.temp_c, site)
    solar = np.where(clear <= 0.0, 0.0, solar)
    return solar, ghi


def _point_load(weather: WeatherSeries, site: SiteConfig) -> np.ndarray:
    return np.array(
        [total_load_kw(ts, float(t), site) for ts, t in zip(weather.timestamps, weather.temp_c)],
        dtype=float,
    )


def _default_start() -> datetime:
    # Monday 13 July 2026, a PJM summer peak-season weekday.
    return datetime(2026, 7, 13, 0, 0, tzinfo=MARYLAND_TZ)


def build_history(
    start: datetime,
    *,
    days: int = 7,
    site: SiteConfig | None = None,
    seed: int = 7,
) -> tuple[WeatherSeries, np.ndarray, np.ndarray]:
    site = site or SiteConfig()
    hist_start = _as_local(start) - timedelta(days=days)
    timestamps = fifteen_minute_index(hist_start, hours=days * 24)
    weather = generate_weather(timestamps, seed=seed, forecast_error=False)
    solar, load, _ = realize_solar_and_load(weather, site, seed=seed + 3, noise=True)
    return weather, solar, load


def forecast(
    start: datetime | None = None,
    *,
    horizon_hours: int = 48,
    site: SiteConfig | None = None,
    weather: WeatherSeries | None = None,
    history_solar_kw: np.ndarray | None = None,
    history_load_kw: np.ndarray | None = None,
    seed: int = 7,
) -> ForecastResult:
    """Issue a calibrated 15-minute P10/P50/P90 forecast for solar, load, and net load."""
    if horizon_hours not in (24, 48):
        raise ValueError("horizon_hours must be 24 or 48")
    site = site or SiteConfig()
    start = _as_local(start or _default_start())
    timestamps = fifteen_minute_index(start, horizon_hours)
    if weather is None:
        weather = generate_weather(timestamps, seed=seed, forecast_error=True)
    elif len(weather.timestamps) != len(timestamps):
        raise ValueError("weather length must match the forecast horizon")

    solar_mu, ghi = _point_solar(weather, site)
    load_mu = _point_load(weather, site)
    scale = _horizon_scale(len(timestamps))

    solar_sigma = (0.055 * solar_mu + 0.10 * weather.cloud_cover * site.pv_capacity_kw * (ghi > 1.0)) * scale
    load_sigma = (0.045 * load_mu + 4.5) * scale
    solar_sigma = np.where(ghi <= 1.0, 0.0, np.maximum(solar_sigma, 0.8))
    load_sigma = np.maximum(load_sigma, 2.0)

    calibration = {"solar_scale": 1.0, "load_scale": 1.0}
    if history_solar_kw is not None and history_load_kw is not None:
        hist_weather, _, _ = build_history(start, days=7, site=site, seed=seed)
        # Recompute history point forecasts on realized weather for residual calibration.
        hist_solar_mu, hist_ghi = _point_solar(hist_weather, site)
        hist_load_mu = _point_load(hist_weather, site)
        hist_solar_sigma = 0.055 * hist_solar_mu + 0.10 * hist_weather.cloud_cover * site.pv_capacity_kw * (hist_ghi > 1.0)
        hist_load_sigma = 0.045 * hist_load_mu + 4.5
        n = min(len(history_solar_kw), len(hist_solar_mu))
        solar_sigma_hist, solar_scale = _calibrate_sigma(
            hist_solar_mu[:n], np.maximum(hist_solar_sigma[:n], 0.8), np.asarray(history_solar_kw[:n], dtype=float)
        )
        load_sigma_hist, load_scale = _calibrate_sigma(
            hist_load_mu[:n], np.maximum(hist_load_sigma[:n], 2.0), np.asarray(history_load_kw[:n], dtype=float)
        )
        solar_sigma = solar_sigma * solar_scale
        load_sigma = load_sigma * load_scale
        calibration = {
            "solar_scale": solar_scale,
            "load_scale": load_scale,
            "history_solar_sigma_median": float(np.median(solar_sigma_hist)),
            "history_load_sigma_median": float(np.median(load_sigma_hist)),
        }

    solar_q = _gaussian_quantiles(solar_mu, solar_sigma, lower=0.0, upper=site.pv_capacity_kw)
    load_q = _gaussian_quantiles(load_mu, load_sigma, lower=0.0, upper=None)
    # Night solar is identically zero, including uncertainty bands.
    night = ghi <= 1.0
    for arr in (solar_q.p10, solar_q.p50, solar_q.p90, solar_q.mu, solar_q.sigma):
        arr[night] = 0.0

    net_mu = load_q.p50 - solar_q.p50
    # Net-load uncertainty combines independent solar and load bands.
    net_sigma = np.sqrt(load_q.sigma ** 2 + solar_q.sigma ** 2)
    net_q = QuantileForecast(
        p10=load_q.p10 - solar_q.p90,
        p50=net_mu,
        p90=load_q.p90 - solar_q.p10,
        mu=net_mu,
        sigma=net_sigma,
    )
    return ForecastResult(
        timestamps=timestamps,
        solar_kw=solar_q,
        load_kw=load_q,
        net_load_kw=net_q,
        ghi_wm2=ghi,
        temp_c=weather.temp_c,
        cloud_cover=weather.cloud_cover,
        horizon_hours=horizon_hours,
        site=site,
        calibration=calibration,
    )


def persistence_baseline(
    history: np.ndarray,
    horizon_steps: int,
    *,
    season_steps: int = STEPS_PER_DAY,
) -> np.ndarray:
    """24-hour persistence: each lead copies the observation from the same clock time yesterday."""
    hist = np.asarray(history, dtype=float)
    if hist.size < season_steps:
        raise ValueError("persistence requires at least 24 hours of history")
    out = np.zeros(horizon_steps, dtype=float)
    for i in range(horizon_steps):
        src = hist.size - season_steps + (i % season_steps)
        # After 24 h, persistence rolls the copied day forward.
        if i >= season_steps:
            src = hist.size - season_steps + (i % season_steps)
        out[i] = hist[src]
    return out


def score_forecast(
    quantile: QuantileForecast,
    observation: np.ndarray,
) -> AccuracyMetrics:
    y = np.asarray(observation, dtype=float)
    p50 = quantile.p50
    inside = (y >= quantile.p10) & (y <= quantile.p90)
    crps = float(np.mean(crps_gaussian(quantile.mu, np.maximum(quantile.sigma, 1e-6), y)))
    pinball = float(np.mean(pinball_loss(0.5, p50, y)))
    return AccuracyMetrics(
        mae=mae(p50, y),
        rmse=rmse(p50, y),
        crps=crps,
        coverage_80=float(np.mean(inside)),
        pinball_p50=pinball,
    )


def score_point_as_persistence(point: np.ndarray, observation: np.ndarray) -> AccuracyMetrics:
    """Score a deterministic persistence path with a residual-based Gaussian CRPS."""
    y = np.asarray(observation, dtype=float)
    mu = np.asarray(point, dtype=float)
    resid = y - mu
    sigma = np.full_like(mu, max(float(np.std(resid)), 1e-3))
    q = _gaussian_quantiles(mu, sigma, lower=-1e9, upper=None)
    return score_forecast(q, y)


def evaluate_forecast(
    start: datetime | None = None,
    *,
    horizon_hours: int = 48,
    site: SiteConfig | None = None,
    seed: int = 7,
) -> tuple[ForecastResult, AccuracyReport, dict[str, np.ndarray]]:
    """Backtest the physical forecaster against 24-hour persistence."""
    site = site or SiteConfig()
    start = _as_local(start or _default_start())
    hist_weather, hist_solar, hist_load = build_history(start, days=7, site=site, seed=seed)
    future_ts = fifteen_minute_index(start, horizon_hours)
    truth_weather = generate_weather(future_ts, seed=seed + 101, forecast_error=False)
    truth_solar, truth_load, _ = realize_solar_and_load(truth_weather, site, seed=seed + 19, noise=True)
    fcst = forecast(
        start,
        horizon_hours=horizon_hours,
        site=site,
        weather=generate_weather(future_ts, seed=seed + 101, forecast_error=True),
        history_solar_kw=hist_solar,
        history_load_kw=hist_load,
        seed=seed,
    )
    persist_solar = persistence_baseline(hist_solar, fcst.n_steps)
    persist_load = persistence_baseline(hist_load, fcst.n_steps)
    persist_solar = np.where(fcst.ghi_wm2 <= 1.0, 0.0, np.maximum(persist_solar, 0.0))
    persist_load = np.maximum(persist_load, 0.0)
    truth_net = truth_load - truth_solar
    persist_net = persist_load - persist_solar
    report = AccuracyReport(
        solar=score_forecast(fcst.solar_kw, truth_solar),
        load=score_forecast(fcst.load_kw, truth_load),
        net_load=score_forecast(fcst.net_load_kw, truth_net),
        persistence_solar=score_point_as_persistence(persist_solar, truth_solar),
        persistence_load=score_point_as_persistence(persist_load, truth_load),
        persistence_net_load=score_point_as_persistence(persist_net, truth_net),
    )
    artifacts = {
        "truth_solar": truth_solar,
        "truth_load": truth_load,
        "truth_net": truth_net,
        "persist_solar": persist_solar,
        "persist_load": persist_load,
        "history_solar": hist_solar,
        "history_load": hist_load,
        "history_temp": hist_weather.temp_c,
    }
    return fcst, report, artifacts


def format_accuracy_table(report: AccuracyReport) -> str:
    rows = [
        ("solar P50", report.solar, report.persistence_solar),
        ("load P50", report.load, report.persistence_load),
        ("net load P50", report.net_load, report.persistence_net_load),
    ]
    header = f"{'series':<16} {'MAE':>8} {'RMSE':>8} {'CRPS':>8} {'pMAE':>8} {'pRMSE':>8} {'pCRPS':>8} {'cover':>7}"
    lines = [header, "-" * len(header)]
    for name, model, persist in rows:
        lines.append(
            f"{name:<16} {model.mae:8.2f} {model.rmse:8.2f} {model.crps:8.2f} "
            f"{persist.mae:8.2f} {persist.rmse:8.2f} {persist.crps:8.2f} {model.coverage_80:7.2%}"
        )
    return "\n".join(lines)
