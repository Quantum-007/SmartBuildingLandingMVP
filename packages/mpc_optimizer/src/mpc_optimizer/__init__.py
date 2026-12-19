"""Maryland neighborhood microgrid receding-horizon MPC optimizer."""

from mpc_optimizer.flask_adapter import dispatch_from_request, result_to_payload
from mpc_optimizer.mpc import RecedingHorizonMPC, solve_dispatch
from mpc_optimizer.naive import simulate_naive
from mpc_optimizer.scenarios import build_scenario
from mpc_optimizer.types import DispatchResult, MicrogridProblem

__all__ = [
    "DispatchResult",
    "MicrogridProblem",
    "RecedingHorizonMPC",
    "build_scenario",
    "dispatch_from_request",
    "result_to_payload",
    "simulate_naive",
    "solve_dispatch",
]

__version__ = "1.0.0"
