"""IEEE 2030.5 DER control adapter and neighborhood fleet dispatcher."""

from __future__ import annotations

from dataclasses import dataclass, field
from urllib.error import URLError
from urllib.request import Request, urlopen

from protocol_gateway.clock import Clock, SystemClock
from protocol_gateway.exceptions import ProtocolError, ProtocolTimeoutError, ValidationError
from protocol_gateway.ieee2030_5.codec import parse_der_controls
from protocol_gateway.ieee2030_5.curves import (
    default_freq_watt_curve,
    default_volt_var_curve,
    enforce_export_limit,
    freq_watt_setpoint,
    volt_var_setpoint,
)
from protocol_gateway.ieee2030_5.models import DerAsset, DerControl, DerControlMode, DispatchResult
from protocol_gateway.interfaces import ProtocolAdapter
from protocol_gateway.types import ProtocolKind, Quality, TelemetryPoint, WriteResult


@dataclass
class Ieee2030_5Adapter(ProtocolAdapter):
    base_url: str
    assets: dict[str, DerAsset]
    timeout_s: float = 2.0
    clock: Clock = field(default_factory=SystemClock)
    kind: ProtocolKind = field(default=ProtocolKind.IEEE_2030_5, init=False)
    last_dispatch: dict[str, DispatchResult] = field(default_factory=dict)

    def connect(self) -> None:
        if not self.heartbeat():
            raise ProtocolError(f"IEEE 2030.5 server unreachable at {self.base_url}")

    def close(self) -> None:
        return

    def heartbeat(self) -> bool:
        try:
            self._get("/health")
            return True
        except (ProtocolError, ProtocolTimeoutError, URLError, OSError):
            return False

    def read(self, point_id: str) -> TelemetryPoint:
        if point_id.startswith("der.") and point_id.endswith(".commanded_w"):
            der_id = point_id.split(".")[1]
            dispatch = self.last_dispatch.get(der_id)
            value = 0.0 if dispatch is None else dispatch.active_power_w
            unit = "W"
        else:
            raise ValidationError(f"Unknown IEEE 2030.5 point {point_id}")
        return TelemetryPoint(
            point_id=point_id,
            value=value,
            unit=unit,
            timestamp=self.clock.now(),
            quality=Quality.GOOD,
            source=self.kind,
            asset_id=point_id.split(".")[1] if "." in point_id else "der",
        )

    def write(self, point_id: str, value: float, **kwargs: object) -> WriteResult:
        raise ValidationError("IEEE 2030.5 adapter applies DERControls; it does not take raw writes")

    def fetch_controls(self) -> list[DerControl]:
        xml_text = self._get("/derp/1/derc")
        return parse_der_controls(xml_text)

    def apply_controls(self, controls: list[DerControl] | None = None) -> dict[str, DispatchResult]:
        selected = controls if controls is not None else self.fetch_controls()
        by_der: dict[str, list[DerControl]] = {der_id: [] for der_id in self.assets}
        fleet_limit: float | None = None
        for control in sorted(selected, key=lambda item: item.primacy):
            if control.der_id in {"*", "fleet"} and control.mode == DerControlMode.MAX_LIM_W:
                fleet_limit = control.value
                continue
            if control.der_id not in by_der:
                raise ValidationError(f"DERControl targets unknown inverter {control.der_id}")
            by_der[control.der_id].append(control)
        results: dict[str, DispatchResult] = {}
        for der_id, asset in self.assets.items():
            results[der_id] = self._dispatch_one(asset, by_der.get(der_id, []))
        if fleet_limit is not None:
            results = self._enforce_fleet_limit(results, fleet_limit)
        self.last_dispatch = results
        self._publish_status(results)
        return results

    def dispatch_fleet(self, total_export_w: float) -> dict[str, DispatchResult]:
        if total_export_w < 0:
            raise ValidationError("Fleet export target cannot be negative")
        remaining = total_export_w
        results: dict[str, DispatchResult] = {}
        ordered = sorted(self.assets.values(), key=lambda asset: asset.der_id)
        headroom = {asset.der_id: min(asset.nameplate_w, asset.export_limit_w) for asset in ordered}
        total_headroom = sum(headroom.values()) or 1.0
        for asset in ordered:
            share = total_export_w * (headroom[asset.der_id] / total_headroom)
            allocated = min(share, headroom[asset.der_id], remaining)
            remaining -= allocated
            limited, _ = enforce_export_limit(allocated, asset.export_limit_w)
            results[asset.der_id] = DispatchResult(
                der_id=asset.der_id,
                active_power_w=limited,
                reactive_power_var=asset.commanded_var,
                export_limit_w=asset.export_limit_w,
                limited_by=("fleet_dispatch",) if limited < share else (),
            )
        self.last_dispatch = results
        return results

    def _dispatch_one(self, asset: DerAsset, controls: list[DerControl]) -> DispatchResult:
        active = min(asset.nameplate_w, max(0.0, asset.measured_w if asset.measured_w else asset.nameplate_w))
        reactive = 0.0
        limit = asset.export_limit_w
        reasons: list[str] = []
        volt_var = default_volt_var_curve()
        freq_watt = default_freq_watt_curve()
        for control in controls:
            if control.mode == DerControlMode.MAX_LIM_W and control.value is not None:
                limit = min(limit, control.value)
                reasons.append("export_limit")
            elif control.mode == DerControlMode.FIXED_W and control.value is not None:
                active = control.value
                reasons.append("fixed_w")
            elif control.mode == DerControlMode.TARGET_W and control.value is not None:
                active = control.value
                reasons.append("target_w")
            elif control.mode == DerControlMode.VOLT_VAR:
                volt_var = control.curve or volt_var
            elif control.mode == DerControlMode.FREQ_WATT:
                freq_watt = control.curve or freq_watt
        active = freq_watt_setpoint(freq_watt, asset.measured_hz, min(active, asset.nameplate_w))
        if active < min(asset.nameplate_w, asset.measured_w or asset.nameplate_w):
            reasons.append("freq_watt")
        reactive = volt_var_setpoint(volt_var, asset.measured_v_pu, asset.max_var)
        if abs(reactive) > 1e-6:
            reasons.append("volt_var")
        limited, clamped = enforce_export_limit(active, min(limit, asset.nameplate_w))
        if clamped:
            reasons.append("export_limit")
        asset.commanded_w = limited
        asset.commanded_var = reactive
        return DispatchResult(
            der_id=asset.der_id,
            active_power_w=limited,
            reactive_power_var=reactive,
            export_limit_w=limit,
            limited_by=tuple(dict.fromkeys(reasons)),
        )

    def _enforce_fleet_limit(
        self, results: dict[str, DispatchResult], fleet_limit: float
    ) -> dict[str, DispatchResult]:
        total = sum(item.active_power_w for item in results.values())
        if total <= fleet_limit or total <= 0:
            return results
        scale = fleet_limit / total
        scaled: dict[str, DispatchResult] = {}
        for der_id, item in results.items():
            scaled[der_id] = DispatchResult(
                der_id=der_id,
                active_power_w=item.active_power_w * scale,
                reactive_power_var=item.reactive_power_var,
                export_limit_w=min(item.export_limit_w, fleet_limit),
                limited_by=tuple(dict.fromkeys((*item.limited_by, "fleet_export_limit"))),
            )
        return scaled

    def _publish_status(self, results: dict[str, DispatchResult]) -> None:
        body = "".join(
            f"<DERStatus derID=\"{item.der_id}\" w=\"{item.active_power_w}\" var=\"{item.reactive_power_var}\"/>"
            for item in results.values()
        )
        try:
            self._put("/der/status", f"<DERStatusList>{body}</DERStatusList>")
        except ProtocolError:
            # Status reporting is best-effort; dispatch itself already succeeded locally.
            return

    def _get(self, path: str) -> str:
        request = Request(self.base_url.rstrip("/") + path, method="GET")
        try:
            with urlopen(request, timeout=self.timeout_s) as response:
                return response.read().decode("utf-8")
        except TimeoutError as exc:
            raise ProtocolTimeoutError("IEEE 2030.5 GET timed out") from exc
        except URLError as exc:
            raise ProtocolError(f"IEEE 2030.5 GET failed: {exc}") from exc

    def _put(self, path: str, payload: str) -> None:
        request = Request(
            self.base_url.rstrip("/") + path,
            data=payload.encode("utf-8"),
            method="PUT",
            headers={"Content-Type": "application/sep+xml"},
        )
        try:
            with urlopen(request, timeout=self.timeout_s) as response:
                response.read()
        except TimeoutError as exc:
            raise ProtocolTimeoutError("IEEE 2030.5 PUT timed out") from exc
        except URLError as exc:
            raise ProtocolError(f"IEEE 2030.5 PUT failed: {exc}") from exc
