"""Radial feeder topology for the Silver Spring / Bethesda neighborhood."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, replace

from feeder_twin.constants import (
    MAX_CUSTOMER_NODES,
    MIN_CUSTOMER_NODES,
    S_BASE_MVA,
    V_BASE_KV,
    Z_LATERAL_OHM_PER_MI,
    Z_SERVICE_OHM_PER_MI,
    Z_TRUNK_OHM_PER_MI,
)
from feeder_twin.types import CUSTOMER_KINDS, Branch, Bus, NodeKind, Transformer


@dataclass
class TreeIndex:
    slack: int
    parent: dict[int, int | None]
    parent_branch: dict[int, int | None]
    children: dict[int, list[int]]
    child_branches: dict[int, list[int]]
    preorder: list[int]
    postorder: list[int]
    energized: set[int]


@dataclass
class FeederNetwork:
    name: str
    v_base_kv: float
    s_base_mva: float
    buses: list[Bus]
    branches: list[Branch]
    transformers: list[Transformer]
    slack_bus: int = 0

    def bus(self, idx: int) -> Bus:
        return self.buses[idx]

    def customer_buses(self) -> list[Bus]:
        return [b for b in self.buses if b.kind in CUSTOMER_KINDS]

    def n_customers(self) -> int:
        return len(self.customer_buses())

    def z_base_ohm(self) -> float:
        return (self.v_base_kv**2) / self.s_base_mva

    def with_injections(
        self, p_kw: dict[int, float], q_kvar: dict[int, float]
    ) -> FeederNetwork:
        buses = []
        for bus in self.buses:
            buses.append(
                replace(
                    bus,
                    p_kw=float(p_kw.get(bus.idx, bus.p_kw)),
                    q_kvar=float(q_kvar.get(bus.idx, bus.q_kvar)),
                )
            )
        return replace(self, buses=buses)

    def with_open_branches(self, open_ids: set[int]) -> FeederNetwork:
        branches = [
            replace(br, is_open=br.idx in open_ids or br.is_open) for br in self.branches
        ]
        return replace(self, branches=branches)

    def with_slack(self, slack_bus: int) -> FeederNetwork:
        return replace(self, slack_bus=slack_bus)

    def clone(self) -> FeederNetwork:
        return deepcopy(self)

    def tree(self, slack: int | None = None) -> TreeIndex:
        root = self.slack_bus if slack is None else slack
        adj: dict[int, list[tuple[int, int]]] = {b.idx: [] for b in self.buses}
        for br in self.branches:
            if br.is_open:
                continue
            adj[br.from_bus].append((br.to_bus, br.idx))
            adj[br.to_bus].append((br.from_bus, br.idx))

        parent: dict[int, int | None] = {b.idx: None for b in self.buses}
        parent_branch: dict[int, int | None] = {b.idx: None for b in self.buses}
        children: dict[int, list[int]] = {b.idx: [] for b in self.buses}
        child_branches: dict[int, list[int]] = {b.idx: [] for b in self.buses}
        preorder: list[int] = []
        visited = {root}
        stack = [root]
        while stack:
            u = stack.pop()
            preorder.append(u)
            for v, br_idx in adj[u]:
                if v in visited:
                    continue
                visited.add(v)
                parent[v] = u
                parent_branch[v] = br_idx
                children[u].append(v)
                child_branches[u].append(br_idx)
                stack.append(v)

        postorder = list(reversed(preorder))
        return TreeIndex(
            slack=root,
            parent=parent,
            parent_branch=parent_branch,
            children=children,
            child_branches=child_branches,
            preorder=preorder,
            postorder=postorder,
            energized=visited,
        )


def _z(length_mi: float, ohm_per_mi: tuple[float, float]) -> tuple[float, float]:
    r, x = ohm_per_mi
    return r * length_mi, x * length_mi


def _xfmr_ohm(rating_kva: float, r_pu: float, x_pu: float, v_kv: float) -> tuple[float, float]:
    z_base = (v_kv**2) / (rating_kva / 1000.0)
    return r_pu * z_base, x_pu * z_base


def build_two_bus_feeder(
    r_ohm: float = 0.40,
    x_ohm: float = 0.55,
    p_kw: float = 800.0,
    q_kvar: float = 250.0,
) -> FeederNetwork:
    """Minimal radial feeder used for analytical power-flow checks."""
    buses = [
        Bus(0, "slack", NodeKind.SUBSTATION, customers=0),
        Bus(1, "load", NodeKind.APARTMENT, p_kw=p_kw, q_kvar=q_kvar, transformer_kva=1500.0),
    ]
    branches = [
        Branch(0, "line", 0, 1, r_ohm, x_ohm, rating_kva=5000.0, length_mi=0.5),
    ]
    transformers = [
        Transformer(0, "T-load", 1, 1500.0),
    ]
    return FeederNetwork(
        name="two-bus",
        v_base_kv=V_BASE_KV,
        s_base_mva=S_BASE_MVA,
        buses=buses,
        branches=branches,
        transformers=transformers,
    )


def build_maryland_feeder() -> FeederNetwork:
    """Build the flagship Silver Spring feeder with 40 neighborhood nodes."""
    buses: list[Bus] = []
    branches: list[Branch] = []
    transformers: list[Transformer] = []

    def add_bus(bus: Bus) -> int:
        buses.append(bus)
        return bus.idx

    def add_branch(
        name: str,
        frm: int,
        to: int,
        length_mi: float,
        z_mi: tuple[float, float],
        rating_kva: float,
        extra_r: float = 0.0,
        extra_x: float = 0.0,
    ) -> None:
        r, x = _z(length_mi, z_mi)
        branches.append(
            Branch(
                idx=len(branches),
                name=name,
                from_bus=frm,
                to_bus=to,
                r_ohm=r + extra_r,
                x_ohm=x + extra_x,
                rating_kva=rating_kva,
                length_mi=length_mi,
            )
        )

    add_bus(Bus(0, "Pepco Silver Spring Substation", NodeKind.SUBSTATION, customers=0))
    add_bus(Bus(1, "Feeder Head SS-12", NodeKind.FEEDER, customers=0))
    add_bus(Bus(2, "Trunk East", NodeKind.FEEDER, customers=0))
    add_bus(Bus(3, "Trunk West", NodeKind.FEEDER, customers=0))
    add_bus(Bus(4, "Lateral Civic", NodeKind.FEEDER, customers=0))
    add_bus(Bus(5, "Lateral Metro", NodeKind.FEEDER, customers=0))
    add_bus(Bus(6, "Lateral Woodside", NodeKind.FEEDER, customers=0))
    add_bus(Bus(7, "Lateral Fenton", NodeKind.FEEDER, customers=0))
    add_bus(Bus(8, "Lateral Sligo", NodeKind.FEEDER, customers=0))
    add_bus(Bus(9, "Lateral Georgia", NodeKind.FEEDER, customers=0))

    add_branch("sub-head", 0, 1, 0.15, Z_TRUNK_OHM_PER_MI, 12000.0)
    add_branch("head-east", 1, 2, 0.35, Z_TRUNK_OHM_PER_MI, 9000.0)
    add_branch("head-west", 1, 3, 0.40, Z_TRUNK_OHM_PER_MI, 9000.0)
    add_branch("east-civic", 2, 4, 0.22, Z_LATERAL_OHM_PER_MI, 5000.0)
    add_branch("east-metro", 2, 5, 0.28, Z_LATERAL_OHM_PER_MI, 5000.0)
    add_branch("east-woodside", 2, 6, 0.45, Z_LATERAL_OHM_PER_MI, 4000.0)
    add_branch("west-fenton", 3, 7, 0.25, Z_LATERAL_OHM_PER_MI, 5000.0)
    add_branch("west-sligo", 3, 8, 0.38, Z_LATERAL_OHM_PER_MI, 4000.0)
    add_branch("west-georgia", 3, 9, 0.50, Z_LATERAL_OHM_PER_MI, 4000.0)

    customers: list[tuple[str, NodeKind, int, float, float, float, float, int, bool]] = [
        # name, kind, parent lateral, peak_kw, solar_kw, batt_kwh, xfmr_kva, customers, critical
        ("Quantum Estate Silver Spring", NodeKind.SMART_BUILDING, 4, 980.0, 1680.0, 1800.0, 2000.0, 1, True),
        ("Woodside Community Clinic", NodeKind.CLINIC, 4, 140.0, 60.0, 200.0, 300.0, 1, True),
        ("Silver Spring Civic Center", NodeKind.COMMUNITY_CENTER, 4, 95.0, 40.0, 120.0, 225.0, 1, True),
        ("Metro EV Plaza", NodeKind.EV_CHARGER, 5, 180.0, 0.0, 0.0, 300.0, 1, False),
        ("Civic Center EV Hub", NodeKind.EV_CHARGER, 4, 90.0, 0.0, 0.0, 150.0, 1, False),
        ("Sligo DC Fast Charge", NodeKind.EV_CHARGER, 8, 150.0, 0.0, 0.0, 300.0, 1, False),
        ("Fenton Apartments A", NodeKind.APARTMENT, 7, 110.0, 35.0, 0.0, 225.0, 48, False),
        ("Fenton Apartments B", NodeKind.APARTMENT, 7, 95.0, 30.0, 0.0, 150.0, 36, False),
        ("Georgia Avenue Flats", NodeKind.APARTMENT, 9, 130.0, 40.0, 0.0, 225.0, 52, False),
        ("Sligo Creek Residences", NodeKind.APARTMENT, 8, 88.0, 25.0, 0.0, 150.0, 32, False),
        ("Metro Overlook Apartments", NodeKind.APARTMENT, 5, 120.0, 45.0, 0.0, 225.0, 44, False),
        ("Wayne Avenue Lofts", NodeKind.APARTMENT, 5, 76.0, 20.0, 0.0, 150.0, 28, False),
        ("Woodside Garden Apartments", NodeKind.APARTMENT, 6, 84.0, 22.0, 0.0, 150.0, 30, False),
        ("East-West Highway Court", NodeKind.APARTMENT, 9, 70.0, 18.0, 0.0, 112.5, 24, False),
        ("Thayer Avenue Midrise", NodeKind.APARTMENT, 7, 102.0, 28.0, 0.0, 225.0, 40, False),
        ("Colesville Road House", NodeKind.APARTMENT, 6, 64.0, 16.0, 0.0, 112.5, 20, False),
        ("Woodside Townhomes 1", NodeKind.TOWNHOME, 6, 28.0, 8.0, 0.0, 50.0, 8, False),
        ("Woodside Townhomes 2", NodeKind.TOWNHOME, 6, 26.0, 7.5, 0.0, 50.0, 8, False),
        ("Woodside Townhomes 3", NodeKind.TOWNHOME, 6, 30.0, 9.0, 0.0, 50.0, 8, False),
        ("Sligo Townhomes 1", NodeKind.TOWNHOME, 8, 24.0, 8.0, 0.0, 50.0, 7, False),
        ("Sligo Townhomes 2", NodeKind.TOWNHOME, 8, 27.0, 8.5, 0.0, 50.0, 8, False),
        ("Sligo Townhomes 3", NodeKind.TOWNHOME, 8, 25.0, 7.0, 0.0, 50.0, 7, False),
        ("Georgia Townhomes 1", NodeKind.TOWNHOME, 9, 29.0, 9.0, 0.0, 50.0, 8, False),
        ("Georgia Townhomes 2", NodeKind.TOWNHOME, 9, 31.0, 8.0, 0.0, 50.0, 9, False),
        ("Fenton Townhomes 1", NodeKind.TOWNHOME, 7, 23.0, 6.5, 0.0, 37.5, 6, False),
        ("Fenton Townhomes 2", NodeKind.TOWNHOME, 7, 22.0, 6.0, 0.0, 37.5, 6, False),
        ("Dale Drive Cottages", NodeKind.TOWNHOME, 6, 21.0, 7.0, 0.0, 37.5, 6, False),
        ("Nolte Townhomes", NodeKind.TOWNHOME, 8, 26.0, 8.0, 0.0, 50.0, 8, False),
        ("Second Avenue Row", NodeKind.TOWNHOME, 9, 24.0, 7.0, 0.0, 50.0, 7, False),
        ("Grove Street Homes", NodeKind.TOWNHOME, 5, 20.0, 6.0, 0.0, 37.5, 6, False),
        ("Ellsworth Place Mixed Use", NodeKind.MIXED_USE, 5, 85.0, 40.0, 0.0, 150.0, 6, False),
        ("Fenton Village Retail", NodeKind.MIXED_USE, 7, 72.0, 32.0, 0.0, 150.0, 5, False),
        ("Georgia Market Block", NodeKind.MIXED_USE, 9, 68.0, 28.0, 0.0, 112.5, 4, False),
        ("Sligo Mixed Use", NodeKind.MIXED_USE, 8, 54.0, 22.0, 0.0, 112.5, 4, False),
        ("Dixon Avenue Solar Homes", NodeKind.SOLAR_HOME, 6, 18.0, 22.0, 0.0, 50.0, 5, False),
        ("Hartwell Solar Homes", NodeKind.SOLAR_HOME, 8, 16.0, 20.0, 0.0, 37.5, 5, False),
        ("Locust Grove Solar Homes", NodeKind.SOLAR_HOME, 9, 17.0, 24.0, 0.0, 50.0, 5, False),
        ("Cameron Solar Homes", NodeKind.SOLAR_HOME, 7, 15.0, 18.0, 0.0, 37.5, 4, False),
        ("Philadelphia Ave Solar Homes", NodeKind.SOLAR_HOME, 5, 19.0, 21.0, 0.0, 50.0, 5, False),
        ("Cedar Street Solar Homes", NodeKind.SOLAR_HOME, 6, 14.0, 19.0, 0.0, 37.5, 4, False),
    ]

    next_id = 10
    for i, (name, kind, parent, peak, solar, batt, xfmr, n_cust, critical) in enumerate(customers):
        bus_id = next_id
        next_id += 1
        q_peak = peak * 0.33
        batt_kw = 1750.0 if kind is NodeKind.SMART_BUILDING else (80.0 if batt > 0 else 0.0)
        add_bus(
            Bus(
                idx=bus_id,
                name=name,
                kind=kind,
                p_kw=peak,
                q_kvar=q_peak,
                is_critical=critical,
                customers=n_cust,
                solar_kw=solar,
                battery_kwh=batt,
                battery_kw=batt_kw,
                transformer_kva=xfmr,
            )
        )
        r_x, x_x = _xfmr_ohm(xfmr, 0.011, 0.048, V_BASE_KV)
        spur = 0.04 + 0.01 * (i % 5)
        add_branch(
            f"svc-{bus_id}",
            parent,
            bus_id,
            spur,
            Z_SERVICE_OHM_PER_MI,
            rating_kva=max(xfmr * 1.4, 80.0),
            extra_r=r_x,
            extra_x=x_x,
        )
        transformers.append(
            Transformer(
                idx=len(transformers),
                name=f"TX-{name}",
                bus_id=bus_id,
                rating_kva=xfmr,
                no_load_kw=max(0.15, xfmr * 0.002),
            )
        )

    # Substation transformer thermal asset
    transformers.insert(
        0,
        Transformer(0, "TX-Substation SS-12", 1, 10000.0, r_pu_xfmr=0.006, x_pu_xfmr=0.08, no_load_kw=12.0),
    )
    for i, tx in enumerate(transformers):
        transformers[i] = Transformer(
            idx=i,
            name=tx.name,
            bus_id=tx.bus_id,
            rating_kva=tx.rating_kva,
            r_pu_xfmr=tx.r_pu_xfmr,
            x_pu_xfmr=tx.x_pu_xfmr,
            no_load_kw=tx.no_load_kw,
        )

    net = FeederNetwork(
        name="Quantum Estate Silver Spring Neighborhood Feeder",
        v_base_kv=V_BASE_KV,
        s_base_mva=S_BASE_MVA,
        buses=buses,
        branches=branches,
        transformers=transformers,
        slack_bus=0,
    )
    n = net.n_customers()
    if not (MIN_CUSTOMER_NODES <= n <= MAX_CUSTOMER_NODES):
        raise RuntimeError(f"customer node count {n} outside [{MIN_CUSTOMER_NODES}, {MAX_CUSTOMER_NODES}]")
    return net
