from feeder_twin.constants import MAX_CUSTOMER_NODES, MIN_CUSTOMER_NODES
from feeder_twin.network import build_maryland_feeder
from feeder_twin.types import NodeKind


def test_neighborhood_has_required_node_count(maryland):
    n = maryland.n_customers()
    assert MIN_CUSTOMER_NODES <= n <= MAX_CUSTOMER_NODES
    kinds = {b.kind for b in maryland.customer_buses()}
    assert NodeKind.SMART_BUILDING in kinds
    assert NodeKind.CLINIC in kinds
    assert NodeKind.COMMUNITY_CENTER in kinds
    assert NodeKind.EV_CHARGER in kinds
    assert NodeKind.TOWNHOME in kinds
    assert NodeKind.APARTMENT in kinds
    assert NodeKind.SOLAR_HOME in kinds


def test_feeder_is_radial_tree(maryland):
    tree = maryland.tree()
    assert tree.slack == 0
    assert len(tree.energized) == len(maryland.buses)
    # Radial: every non-slack energized bus has exactly one parent.
    for bus in maryland.buses:
        if bus.idx == tree.slack:
            assert tree.parent[bus.idx] is None
        else:
            assert tree.parent[bus.idx] is not None


def test_open_branch_islands_downstream(maryland):
    lateral = next(br for br in maryland.branches if br.name == "east-woodside")
    faulted = maryland.with_open_branches({lateral.idx})
    tree = faulted.tree()
    woodside = next(b for b in maryland.buses if b.name == "Lateral Woodside")
    assert woodside.idx not in tree.energized
    assert 0 in tree.energized


def test_rebuild_is_deterministic():
    a = build_maryland_feeder()
    b = build_maryland_feeder()
    assert [bus.name for bus in a.buses] == [bus.name for bus in b.buses]
    assert len(a.branches) == len(b.branches)
