# Maryland Neighborhood Feeder Digital Twin

Standalone physics package that models a Pepco-class 12.47 kV radial feeder serving a flagship Silver Spring / Bethesda commercial smart building and 40 surrounding neighborhood nodes.

The twin is electrically self-contained: DistFlow / LinDistFlow power flow, ANSI C84.1 voltage checks, IEEE C57.91 transformer thermal dynamics, Maryland weather and load profiles, microgrid islanding / black-start, and Monte Carlo resilience scoring.

## Install

```bash
cd packages/feeder_twin
python3 -m pip install -e ".[dev]"
```

## CLI demo

```bash
python3 -m feeder_twin demo --season summer_heatwave --hours 24
python3 -m feeder_twin montecarlo --trials 24 --seed 42 --season summer_heatwave
```

## Tests

```bash
cd packages/feeder_twin
python3 -m pytest
```

The suite checks Kirchhoff power balance, voltage-drop direction under import versus export, ANSI C84.1 detection, transformer thermal monotonicity, and Monte Carlo reproducibility with fixed seeds.

## Physics

- **LinDistFlow / DistFlow** radial solver on a tree rooted at the utility substation. DistFlow iterates Baran–Wu branch-flow equations and reports I²R losses.
- **ANSI C84.1 Range A** flags service voltage outside 0.95–1.05 p.u.
- **IEEE C57.91** top-oil and winding hot-spot temperatures with load-dependent ultimate rises.
- **Maryland profiles** for Chesapeake summer heatwave, winter freeze, and shoulder season, including rooftop solar, EV charging, and heat-pump HVAC.
- **Islanding / black-start** uses the smart-building battery as a grid-forming source and restores the clinic and community center first.
- **Monte Carlo** samples feeder faults, cloud transients, and utility outages and writes SAIDI/SAIFI, voltage-violation rate, unserved energy, and critical-node uptime.

This package does not import or modify the repository root application.
