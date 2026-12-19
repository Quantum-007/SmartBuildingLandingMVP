import os
import sys

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
BACKEND_ROOT = os.path.join(REPO_ROOT, 'backend')
sys.path.insert(0, BACKEND_ROOT)
for package in ('feeder_twin', 'mpc_optimizer', 'telemetry_stream', 'protocol_gateway'):
    src = os.path.join(REPO_ROOT, 'packages', package, 'src')
    if os.path.isdir(src):
        sys.path.insert(0, src)
