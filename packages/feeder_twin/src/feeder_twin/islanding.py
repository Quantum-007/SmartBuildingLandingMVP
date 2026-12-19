"""Neighborhood microgrid islanding and black-start stability checks."""

from __future__ import annotations

from feeder_twin.constants import ANSI_V_MIN_PU, F_NOM_HZ
from feeder_twin.network import FeederNetwork
from feeder_twin.powerflow import solve_distflow
from feeder_twin.types import IslandingReport, LoadSnapshot, NodeKind


def _building_bus(network: FeederNetwork) -> int:
    return next(b.idx for b in network.buses if b.kind is NodeKind.SMART_BUILDING)


def _priority(network: FeederNetwork) -> list[int]:
    order = {
        NodeKind.SMART_BUILDING: 0,
        NodeKind.CLINIC: 1,
        NodeKind.COMMUNITY_CENTER: 2,
        NodeKind.APARTMENT: 3,
        NodeKind.MIXED_USE: 4,
        NodeKind.TOWNHOME: 5,
        NodeKind.SOLAR_HOME: 6,
        NodeKind.EV_CHARGER: 7,
    }
    customers = [b for b in network.buses if b.kind in order]
    return [b.idx for b in sorted(customers, key=lambda b: (order[b.kind], b.idx))]


def evaluate_island(
    network: FeederNetwork,
    snapshot: LoadSnapshot,
    available_kw: float,
    inertia_s: float = 2.4,
) -> IslandingReport:
    """Check whether the building-formed island can hold frequency and voltage.

    Non-critical load is shed in reverse priority until the island fits inside
    available grid-forming capacity. Critical nodes are restored first.
    """
    notes: list[str] = []
    building_id = _building_bus(network)
    tree = network.tree(slack=building_id)
    island_buses = [
        i
        for i in tree.energized
        if network.buses[i].kind not in {NodeKind.SUBSTATION, NodeKind.FEEDER}
    ]

    served: list[int] = []
    remaining = available_kw
    for bus_id in _priority(network):
        if bus_id not in tree.energized:
            continue
        demand = snapshot.p_kw.get(bus_id, 0.0)
        if demand <= remaining + 1e-6:
            served.append(bus_id)
            remaining -= demand
        elif network.buses[bus_id].is_critical:
            notes.append(f"critical bus {bus_id} exceeds remaining island capacity")

    unserved = [i for i in island_buses if i not in served]
    served_load = sum(snapshot.p_kw.get(i, 0.0) for i in served)
    reserve = available_kw - served_load
    imbalance_pu = max(-reserve, 0.0) / max(available_kw, 1.0)
    frequency = F_NOM_HZ * (1.0 - 0.08 * imbalance_pu / max(inertia_s, 0.2))
    feasible_balance = reserve >= -0.02 * max(available_kw, 1.0)
    if not feasible_balance:
        notes.append("island generation reserve is negative after load shed")
    elif unserved:
        notes.append(f"shed {len(unserved)} non-critical buses to hold island balance")

    p = dict(snapshot.p_kw)
    q = dict(snapshot.q_kvar)
    for bus in network.buses:
        if bus.idx not in served and bus.idx != building_id:
            p[bus.idx] = 0.0
            q[bus.idx] = 0.0
    # Building inverter is the island slack; its native injection is already in p.
    island_net = network.with_injections(p, q).with_slack(building_id)
    head = next(br.idx for br in network.branches if br.name == "sub-head")
    island_net = island_net.with_open_branches({head})
    pf = solve_distflow(island_net.with_slack(building_id), v_slack=1.01)
    live_v = [b.v_pu for b in pf.buses if b.energized and b.bus_id in set(served) | {building_id}]
    min_v = min(live_v) if live_v else 0.0
    voltage_ok = min_v >= ANSI_V_MIN_PU - 0.01
    if not voltage_ok:
        notes.append("island voltage below ANSI recovery band")
    freq_ok = 59.3 <= frequency <= 60.5
    if not freq_ok:
        notes.append("island frequency outside black-start window")

    critical_ids = [b.idx for b in network.buses if b.is_critical]
    critical_served = all(cid in served or cid not in tree.energized for cid in critical_ids)
    if not critical_served:
        notes.append("one or more critical nodes were not restored")
    black_start_ok = feasible_balance and voltage_ok and freq_ok and critical_served
    if black_start_ok:
        notes.append("black-start sequence restored clinic and civic center")

    return IslandingReport(
        feasible=feasible_balance and voltage_ok and freq_ok,
        black_start_ok=black_start_ok,
        served_buses=served,
        unserved_buses=unserved,
        reserve_kw=reserve,
        frequency_hz=frequency,
        min_v_pu=min_v,
        notes=notes,
    )


def black_start_sequence(network: FeederNetwork) -> list[str]:
    names = {b.idx: b.name for b in network.buses}
    return [names[i] for i in _priority(network)[:6]]
