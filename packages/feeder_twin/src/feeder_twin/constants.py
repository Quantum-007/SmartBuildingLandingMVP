"""Physical, regulatory, and geographic constants for the Maryland feeder twin."""

from __future__ import annotations

# Pepco / Montgomery County primary distribution
V_BASE_KV: float = 12.47
S_BASE_MVA: float = 1.0
F_NOM_HZ: float = 60.0

# ANSI C84.1 Range A utilization voltage
ANSI_V_MIN_PU: float = 0.95
ANSI_V_MAX_PU: float = 1.05

# IEEE C57.91 distribution-transformer thermal limits
HOTSPOT_NORMAL_C: float = 110.0
HOTSPOT_EMERGENCY_C: float = 140.0
TOP_OIL_ALARM_C: float = 105.0

# Neighborhood size bounds required by the twin contract
MIN_CUSTOMER_NODES: int = 24
MAX_CUSTOMER_NODES: int = 50

# Typical ONAN mineral-oil distribution transformer (IEEE C57.91)
DEFAULT_DELTA_THETA_TO_R: float = 55.0  # °C rated top-oil rise
DEFAULT_DELTA_THETA_H_R: float = 25.0  # °C rated hot-spot rise over top-oil
DEFAULT_LOSS_RATIO_R: float = 5.0  # load loss / no-load loss
DEFAULT_OIL_EXPONENT_N: float = 0.8
DEFAULT_WINDING_EXPONENT_M: float = 0.8
DEFAULT_TAU_TO_H: float = 3.0  # hours
DEFAULT_TAU_W_H: float = 0.10  # hours

# Conductor impedances at 75 °C, ohms per mile, 12.47 kV class
Z_TRUNK_OHM_PER_MI: tuple[float, float] = (0.306, 0.627)  # 336.4 kcmil ACSR
Z_LATERAL_OHM_PER_MI: tuple[float, float] = (0.592, 0.681)  # 2/0 ACSR
Z_SERVICE_OHM_PER_MI: tuple[float, float] = (1.120, 0.710)  # 1/0 ACSR

# Maryland climate anchors (°C, W/m²)
CLIMATE = {
    "summer_heatwave": {
        "t_mean_c": 32.0,
        "t_amp_c": 6.5,
        "ghi_peak": 920.0,
        "cloud_mean": 0.18,
        "rh": 0.72,
    },
    "winter_freeze": {
        "t_mean_c": -6.0,
        "t_amp_c": 5.0,
        "ghi_peak": 410.0,
        "cloud_mean": 0.42,
        "rh": 0.58,
    },
    "shoulder": {
        "t_mean_c": 14.5,
        "t_amp_c": 6.0,
        "ghi_peak": 700.0,
        "cloud_mean": 0.30,
        "rh": 0.62,
    },
}
