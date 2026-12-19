"""Radial DistFlow and LinDistFlow solvers with ANSI C84.1 checks."""

from __future__ import annotations

import math
from typing import Iterable

from feeder_twin.constants import ANSI_V_MAX_PU, ANSI_V_MIN_PU
from feeder_twin.network import FeederNetwork, TreeIndex
from feeder_twin.types import (
    BranchPowerFlow,
    BusPowerFlow,
    PowerFlowResult,
    SolverKind,
)


def _s_base_kva(network: FeederNetwork) -> float:
    return network.s_base_mva * 1000.0


def _v_base_v(network: FeederNetwork) -> float:
    return network.v_base_kv * 1000.0


def ansi_c84_violation(v_pu: float) -> bool:
    return v_pu < ANSI_V_MIN_PU or v_pu > ANSI_V_MAX_PU


def _injections_pu(network: FeederNetwork) -> tuple[dict[int, float], dict[int, float]]:
    s_base = _s_base_kva(network)
    p = {b.idx: b.p_kw / s_base for b in network.buses}
    q = {b.idx: b.q_kvar / s_base for b in network.buses}
    return p, q


def _branch_z_pu(network: FeederNetwork) -> dict[int, tuple[float, float]]:
    z_base = network.z_base_ohm()
    return {br.idx: (br.r_ohm / z_base, br.x_ohm / z_base) for br in network.branches}


def _empty_unenergized(network: FeederNetwork, tree: TreeIndex, solver: str) -> PowerFlowResult:
    buses = [
        BusPowerFlow(
            bus_id=b.idx,
            name=b.name,
            v_pu=0.0,
            p_net_kw=b.p_kw,
            q_net_kvar=b.q_kvar,
            energized=False,
            ansi_violation=True,
        )
        for b in network.buses
    ]
    return PowerFlowResult(
        converged=False,
        iterations=0,
        solver=solver,
        slack_bus=tree.slack,
        buses=buses,
        branches=[],
        slack_p_kw=0.0,
        slack_q_kvar=0.0,
        total_loss_kw=0.0,
        min_v_pu=0.0,
        max_v_pu=0.0,
        ansi_violation_buses=[b.idx for b in network.buses],
        reverse_power_flow=False,
        unenergized_buses=[b.idx for b in network.buses],
    )


def _assemble_result(
    network: FeederNetwork,
    tree: TreeIndex,
    solver: str,
    iterations: int,
    converged: bool,
    v_pu: dict[int, float],
    p_br: dict[int, float],
    q_br: dict[int, float],
    p_loss: dict[int, float],
    q_loss: dict[int, float],
) -> PowerFlowResult:
    s_base = _s_base_kva(network)

    bus_rows: list[BusPowerFlow] = []
    violations: list[int] = []
    unenergized: list[int] = []
    energized_v: list[float] = []
    for bus in network.buses:
        live = bus.idx in tree.energized
        v = v_pu.get(bus.idx, 0.0) if live else 0.0
        viol = (not live) or ansi_c84_violation(v)
        if live:
            energized_v.append(v)
            if viol:
                violations.append(bus.idx)
        else:
            unenergized.append(bus.idx)
        bus_rows.append(
            BusPowerFlow(
                bus_id=bus.idx,
                name=bus.name,
                v_pu=v,
                p_net_kw=bus.p_kw,
                q_net_kvar=bus.q_kvar,
                energized=live,
                ansi_violation=viol,
            )
        )

    branch_rows: list[BranchPowerFlow] = []
    reverse = False
    total_loss_kw = 0.0
    branch_by_id = {br.idx: br for br in network.branches}
    for br_idx, p_pu in p_br.items():
        br = branch_by_id[br_idx]
        child = br.to_bus if tree.parent.get(br.to_bus) == br.from_bus else br.from_bus
        parent = tree.parent[child]
        assert parent is not None
        loss_kw = p_loss[br_idx] * s_base
        loss_kvar = q_loss[br_idx] * s_base
        v_from = max(v_pu.get(parent, 1.0), 1e-6)
        s_kva = math.hypot(p_pu * s_base, q_br[br_idx] * s_base)
        current_a = (s_kva * 1000.0) / (math.sqrt(3.0) * v_from * network.v_base_kv * 1000.0)
        loading = 100.0 * s_kva / br.rating_kva if br.rating_kva > 0 else 0.0
        rev = p_pu < -1e-9
        reverse = reverse or rev
        total_loss_kw += max(loss_kw, 0.0)
        branch_rows.append(
            BranchPowerFlow(
                branch_id=br.idx,
                name=br.name,
                from_bus=parent,
                to_bus=child,
                p_kw=p_pu * s_base,
                q_kvar=q_br[br_idx] * s_base,
                p_loss_kw=loss_kw,
                q_loss_kvar=loss_kvar,
                current_a=current_a,
                loading_pct=loading,
                reverse_flow=rev,
            )
        )

    slack_p = 0.0
    slack_q = 0.0
    for br_idx in tree.child_branches[tree.slack]:
        slack_p += p_br[br_idx] * s_base
        slack_q += q_br[br_idx] * s_base
    slack_p += network.buses[tree.slack].p_kw
    slack_q += network.buses[tree.slack].q_kvar

    min_v = min(energized_v) if energized_v else 0.0
    max_v = max(energized_v) if energized_v else 0.0
    return PowerFlowResult(
        converged=converged,
        iterations=iterations,
        solver=solver,
        slack_bus=tree.slack,
        buses=bus_rows,
        branches=sorted(branch_rows, key=lambda r: r.branch_id),
        slack_p_kw=slack_p,
        slack_q_kvar=slack_q,
        total_loss_kw=total_loss_kw,
        min_v_pu=min_v,
        max_v_pu=max_v,
        ansi_violation_buses=violations,
        reverse_power_flow=reverse,
        unenergized_buses=unenergized,
    )


def solve_lindistflow(network: FeederNetwork, v_slack: float = 1.0) -> PowerFlowResult:
    tree = network.tree()
    if tree.slack not in tree.energized:
        return _empty_unenergized(network, tree, SolverKind.LINDISTFLOW.value)

    p_inj, q_inj = _injections_pu(network)
    z_pu = _branch_z_pu(network)
    p_br: dict[int, float] = {}
    q_br: dict[int, float] = {}
    p_loss: dict[int, float] = {}
    q_loss: dict[int, float] = {}

    for bus in tree.postorder:
        if bus == tree.slack:
            continue
        p_down = p_inj[bus]
        q_down = q_inj[bus]
        for child_br in tree.child_branches[bus]:
            p_down += p_br[child_br]
            q_down += q_br[child_br]
        br_idx = tree.parent_branch[bus]
        assert br_idx is not None
        p_br[br_idx] = p_down
        q_br[br_idx] = q_down

    v2: dict[int, float] = {tree.slack: v_slack**2}
    for bus in tree.preorder:
        if bus == tree.slack:
            continue
        parent = tree.parent[bus]
        br_idx = tree.parent_branch[bus]
        assert parent is not None and br_idx is not None
        r, x = z_pu[br_idx]
        v2[bus] = v2[parent] - 2.0 * (r * p_br[br_idx] + x * q_br[br_idx])
        if v2[bus] <= 0.0:
            v2[bus] = 1e-8

    v_pu = {i: math.sqrt(val) for i, val in v2.items()}
    for bus in tree.postorder:
        if bus == tree.slack:
            continue
        br_idx = tree.parent_branch[bus]
        parent = tree.parent[bus]
        assert br_idx is not None and parent is not None
        r, x = z_pu[br_idx]
        i2 = (p_br[br_idx] ** 2 + q_br[br_idx] ** 2) / max(v2[parent], 1e-8)
        p_loss[br_idx] = r * i2
        q_loss[br_idx] = x * i2

    return _assemble_result(
        network,
        tree,
        SolverKind.LINDISTFLOW.value,
        iterations=1,
        converged=True,
        v_pu=v_pu,
        p_br=p_br,
        q_br=q_br,
        p_loss=p_loss,
        q_loss=q_loss,
    )


def solve_distflow(
    network: FeederNetwork,
    v_slack: float = 1.0,
    tol: float = 1e-8,
    max_iter: int = 40,
) -> PowerFlowResult:
    """Iterative Baran-Wu DistFlow with quadratic loss terms."""
    tree = network.tree()
    if tree.slack not in tree.energized:
        return _empty_unenergized(network, tree, SolverKind.DISTFLOW.value)

    p_inj, q_inj = _injections_pu(network)
    z_pu = _branch_z_pu(network)

    seed = solve_lindistflow(network, v_slack=v_slack)
    v_pu = {row.bus_id: max(row.v_pu, 1e-4) for row in seed.buses if row.energized}
    p_br = {row.branch_id: row.p_kw / _s_base_kva(network) for row in seed.branches}
    q_br = {row.branch_id: row.q_kvar / _s_base_kva(network) for row in seed.branches}

    p_loss: dict[int, float] = {br.idx: 0.0 for br in network.branches if not br.is_open}
    q_loss: dict[int, float] = {br.idx: 0.0 for br in network.branches if not br.is_open}
    converged = False
    iterations = 0

    for iterations in range(1, max_iter + 1):
        v2 = {i: v_pu[i] ** 2 for i in v_pu}
        new_p: dict[int, float] = {}
        new_q: dict[int, float] = {}
        for bus in tree.postorder:
            if bus == tree.slack:
                continue
            p_down = p_inj[bus]
            q_down = q_inj[bus]
            for child_br in tree.child_branches[bus]:
                p_down += new_p[child_br]
                q_down += new_q[child_br]
            br_idx = tree.parent_branch[bus]
            parent = tree.parent[bus]
            assert br_idx is not None and parent is not None
            r, x = z_pu[br_idx]
            # Receiving-end power plus series loss using the previous sending-end flow.
            p_prev = p_br.get(br_idx, p_down)
            q_prev = q_br.get(br_idx, q_down)
            i2 = (p_prev**2 + q_prev**2) / max(v2.get(parent, 1.0), 1e-8)
            p_loss[br_idx] = r * i2
            q_loss[br_idx] = x * i2
            new_p[br_idx] = p_down + p_loss[br_idx]
            new_q[br_idx] = q_down + q_loss[br_idx]

        new_v2: dict[int, float] = {tree.slack: v_slack**2}
        collapsed = False
        for bus in tree.preorder:
            if bus == tree.slack:
                continue
            parent = tree.parent[bus]
            br_idx = tree.parent_branch[bus]
            assert parent is not None and br_idx is not None
            r, x = z_pu[br_idx]
            p = new_p[br_idx]
            q = new_q[br_idx]
            vp2 = new_v2[parent]
            i2 = (p**2 + q**2) / max(vp2, 1e-8)
            val = vp2 - 2.0 * (r * p + x * q) + (r**2 + x**2) * i2
            if val <= 0.0:
                collapsed = True
                val = 1e-8
            new_v2[bus] = val

        max_dv = 0.0
        new_v = {}
        for i, val in new_v2.items():
            vi = math.sqrt(val)
            new_v[i] = vi
            max_dv = max(max_dv, abs(vi - v_pu.get(i, vi)))

        p_br, q_br, v_pu = new_p, new_q, new_v
        if max_dv < tol and not collapsed:
            converged = True
            break
        if collapsed and iterations == max_iter:
            converged = False

    return _assemble_result(
        network,
        tree,
        SolverKind.DISTFLOW.value,
        iterations=iterations,
        converged=converged,
        v_pu=v_pu,
        p_br=p_br,
        q_br=q_br,
        p_loss=p_loss,
        q_loss=q_loss,
    )


def solve_power_flow(
    network: FeederNetwork,
    solver: SolverKind | str = SolverKind.DISTFLOW,
    v_slack: float = 1.0,
) -> PowerFlowResult:
    kind = SolverKind(solver)
    if kind is SolverKind.LINDISTFLOW:
        return solve_lindistflow(network, v_slack=v_slack)
    return solve_distflow(network, v_slack=v_slack)


def kirchhoff_residuals(network: FeederNetwork, result: PowerFlowResult) -> dict[str, float]:
    """Return max KCL power-mismatch and global power-balance error in kW."""
    tree = network.tree(result.slack_bus)
    s_mismatch = 0.0
    branch_map = {br.branch_id: br for br in result.branches}
    bus_p = {b.idx: b.p_kw for b in network.buses}

    include_losses = result.solver == SolverKind.DISTFLOW.value
    for bus in tree.energized:
        inflow = 0.0
        if bus != tree.slack:
            parent_br = tree.parent_branch[bus]
            assert parent_br is not None
            row = branch_map[parent_br]
            inflow = row.p_kw - (row.p_loss_kw if include_losses else 0.0)
        outflow = 0.0
        for child_br in tree.child_branches[bus]:
            outflow += branch_map[child_br].p_kw
        local = bus_p[bus]
        if bus == tree.slack:
            mismatch = result.slack_p_kw - local - outflow
        else:
            mismatch = inflow - local - outflow
        s_mismatch = max(s_mismatch, abs(mismatch))

    served_load = sum(network.buses[i].p_kw for i in tree.energized)
    expected_slack = served_load + (result.total_loss_kw if include_losses else 0.0)
    balance = abs(result.slack_p_kw - expected_slack)
    return {"max_kcl_kw": s_mismatch, "global_balance_kw": balance}


def voltage_profile_drops_downstream(result: PowerFlowResult, path: Iterable[int]) -> bool:
    volts = [result.bus_voltage(i) for i in path]
    return all(volts[i] + 1e-9 >= volts[i + 1] for i in range(len(volts) - 1))
