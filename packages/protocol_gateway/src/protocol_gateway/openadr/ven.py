"""OpenADR 2.0b VEN client."""

from __future__ import annotations

from dataclasses import dataclass, field
from urllib.error import URLError
from urllib.request import Request, urlopen

from protocol_gateway.clock import Clock, SystemClock
from protocol_gateway.exceptions import ProtocolError, ProtocolTimeoutError, ValidationError
from protocol_gateway.interfaces import ProtocolAdapter
from protocol_gateway.openadr.codec import encode_created_event, parse_distribute_event
from protocol_gateway.openadr.models import DrEvent, OptType, VenIdentity
from protocol_gateway.openadr.state_machine import DrSessionState, OpenAdrStateMachine
from protocol_gateway.openadr.translator import LoadShedPlan, translate_load_shed
from protocol_gateway.types import ProtocolKind, Quality, TelemetryPoint, WriteResult


@dataclass
class OpenAdrVenClient(ProtocolAdapter):
    vtn_url: str
    identity: VenIdentity
    timeout_s: float = 2.0
    clock: Clock = field(default_factory=SystemClock)
    kind: ProtocolKind = field(default=ProtocolKind.OPENADR_2_0B, init=False)
    machine: OpenAdrStateMachine = field(default_factory=OpenAdrStateMachine)
    last_plan: LoadShedPlan | None = None
    auto_opt_in: bool = True

    def connect(self) -> None:
        if not self.heartbeat():
            raise ProtocolError(f"OpenADR VTN unreachable at {self.vtn_url}")

    def close(self) -> None:
        return

    def heartbeat(self) -> bool:
        try:
            self._get("/health")
            return True
        except (ProtocolError, ProtocolTimeoutError, URLError, OSError):
            return False

    def read(self, point_id: str) -> TelemetryPoint:
        if point_id == "openadr.active_shed_kw":
            value = sum(event.shed_kw() for event in self.machine.active_events())
        elif point_id == "openadr.pending_events":
            value = float(len(self.machine.sessions))
        else:
            raise ValidationError(f"Unknown OpenADR point {point_id}")
        return TelemetryPoint(
            point_id=point_id,
            value=value,
            unit="kW" if point_id.endswith("kw") else "count",
            timestamp=self.clock.now(),
            quality=Quality.GOOD,
            source=self.kind,
            asset_id="openadr",
        )

    def write(self, point_id: str, value: float, **kwargs: object) -> WriteResult:
        raise ValidationError("OpenADR VEN does not accept numeric writes; use opt_in/opt_out")

    def poll_events(self) -> list[DrEvent]:
        xml_text = self._get("/OpenADR2/Simple/2.0b/EiEvent")
        events = parse_distribute_event(xml_text)
        accepted: list[DrEvent] = []
        for event in events:
            if event.utility != self.identity.utility and event.utility is not None:
                # A VEN enrolled with one Maryland utility still accepts PJM coincident peaks.
                if event.utility.value != "pjm" and self.identity.utility.value != "pjm":
                    continue
            session = self.machine.ingest(event)
            if self.auto_opt_in and session.state == DrSessionState.PENDING:
                self.opt_in(event.event_id)
            accepted.append(event)
        self.machine.tick(self.clock.now())
        return accepted

    def opt_in(self, event_id: str) -> None:
        session = self.machine.opt_in(event_id)
        self._post_created(session.event, OptType.OPT_IN)

    def opt_out(self, event_id: str) -> None:
        session = self.machine.opt_out(event_id)
        self._post_created(session.event, OptType.OPT_OUT)
        self.last_plan = None

    def tick(self) -> list[LoadShedPlan]:
        self.machine.tick(self.clock.now())
        plans: list[LoadShedPlan] = []
        for event in self.machine.active_events():
            plan = translate_load_shed(event)
            self.last_plan = plan
            plans.append(plan)
        if not plans:
            self.last_plan = None
        return plans

    def _post_created(self, event: DrEvent, opt: OptType) -> None:
        payload = encode_created_event(
            self.identity.ven_id,
            event.event_id,
            event.modification_number,
            opt.value,
        )
        self._post("/OpenADR2/Simple/2.0b/EiEvent", payload)

    def _get(self, path: str) -> str:
        request = Request(self.vtn_url.rstrip("/") + path, method="GET")
        try:
            with urlopen(request, timeout=self.timeout_s) as response:
                return response.read().decode("utf-8")
        except TimeoutError as exc:
            raise ProtocolTimeoutError("OpenADR GET timed out") from exc
        except URLError as exc:
            raise ProtocolError(f"OpenADR GET failed: {exc}") from exc

    def _post(self, path: str, payload: str) -> str:
        request = Request(
            self.vtn_url.rstrip("/") + path,
            data=payload.encode("utf-8"),
            method="POST",
            headers={"Content-Type": "application/xml"},
        )
        try:
            with urlopen(request, timeout=self.timeout_s) as response:
                return response.read().decode("utf-8")
        except TimeoutError as exc:
            raise ProtocolTimeoutError("OpenADR POST timed out") from exc
        except URLError as exc:
            raise ProtocolError(f"OpenADR POST failed: {exc}") from exc
