"""Hardware and grid protocol gateway for smart buildings and Maryland DER."""

from protocol_gateway.bacnet.adapter import BacnetIpAdapter
from protocol_gateway.gateway import ProtocolGateway
from protocol_gateway.hil.simulator import HilSimulator
from protocol_gateway.ieee2030_5.adapter import Ieee2030_5Adapter
from protocol_gateway.modbus.adapter import ModbusTcpAdapter
from protocol_gateway.openadr.ven import OpenAdrVenClient
from protocol_gateway.watchdog.failover import EdgeWatchdog, FailoverState

__all__ = [
    "BacnetIpAdapter",
    "EdgeWatchdog",
    "FailoverState",
    "HilSimulator",
    "Ieee2030_5Adapter",
    "ModbusTcpAdapter",
    "OpenAdrVenClient",
    "ProtocolGateway",
]

__version__ = "1.0.0"
