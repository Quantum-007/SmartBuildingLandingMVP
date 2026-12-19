from __future__ import annotations

from datetime import timedelta

import pytest

from protocol_gateway.clock import FakeClock
from protocol_gateway.exceptions import ValidationError
from protocol_gateway.hil.simulator import HilSimulator
from protocol_gateway.openadr.codec import encode_distribute_event, parse_distribute_event
from protocol_gateway.openadr.models import DrEvent, EventSignal, EventStatus, OptType, SignalType, VenIdentity
from protocol_gateway.openadr.state_machine import DrSessionState, OpenAdrStateMachine
from protocol_gateway.openadr.translator import translate_load_shed
from protocol_gateway.openadr.ven import OpenAdrVenClient
from protocol_gateway.types import UTILITY_MARKET_CONTEXT, MarylandUtility


def _event(clock: FakeClock, utility: MarylandUtility = MarylandUtility.PEPCO, **kwargs) -> DrEvent:
    start = kwargs.pop("start", clock.now() + timedelta(minutes=10))
    return DrEvent(
        event_id=kwargs.pop("event_id", "PEPCO-1"),
        modification_number=kwargs.pop("modification_number", 0),
        market_context=UTILITY_MARKET_CONTEXT[utility],
        status=kwargs.pop("status", EventStatus.FAR),
        start=start,
        duration=kwargs.pop("duration", timedelta(hours=2)),
        signals=(
            EventSignal("sig-1", "LOAD_DISPATCH", SignalType.DELTA, kwargs.pop("shed_kw", 40.0)),
        ),
        utility=utility,
    )


def test_openadr_payload_validation_rejects_unknown_market(clock: FakeClock) -> None:
    event = _event(clock)
    xml = encode_distribute_event([event]).replace("pepco.com", "unknown.example")
    with pytest.raises(ValidationError):
        parse_distribute_event(xml)


def test_openadr_payload_roundtrip(clock: FakeClock) -> None:
    event = _event(clock, MarylandUtility.BGE, event_id="BGE-77", shed_kw=25.0)
    parsed = parse_distribute_event(encode_distribute_event([event]))
    assert parsed[0].event_id == "BGE-77"
    assert parsed[0].utility == MarylandUtility.BGE
    assert parsed[0].shed_kw() == 25.0


def test_openadr_rejects_stale_modification(clock: FakeClock) -> None:
    machine = OpenAdrStateMachine()
    machine.ingest(_event(clock, modification_number=2))
    with pytest.raises(ValidationError):
        machine.ingest(_event(clock, modification_number=1))


def test_openadr_opt_in_lifecycle(clock: FakeClock) -> None:
    machine = OpenAdrStateMachine()
    event = _event(clock, start=clock.now() + timedelta(minutes=5))
    machine.ingest(event)
    machine.opt_in(event.event_id)
    assert machine.sessions[event.event_id].state == DrSessionState.OPTED_IN
    clock.advance(6 * 60)
    machine.tick(clock.now())
    assert machine.sessions[event.event_id].state == DrSessionState.ACTIVE
    clock.advance(3 * 3600)
    machine.tick(clock.now())
    assert machine.sessions[event.event_id].state == DrSessionState.COMPLETED


def test_openadr_opt_out_prevents_activation(clock: FakeClock) -> None:
    machine = OpenAdrStateMachine()
    event = _event(clock, start=clock.now())
    machine.ingest(event)
    machine.opt_out(event.event_id)
    machine.tick(clock.now())
    assert machine.sessions[event.event_id].state == DrSessionState.OPTED_OUT
    assert machine.active_events() == []


def test_load_shed_translation_hits_evse_lighting_hvac(clock: FakeClock) -> None:
    plan = translate_load_shed(_event(clock, shed_kw=40.0))
    assert plan.evse_current_a == 0.0
    assert plan.lighting_pct < 90.0
    assert plan.zone_setpoint_f >= 74.0
    assert plan.estimated_shed_kw > 0
    assert 60.0 <= plan.zone_setpoint_f <= 85.0


def test_ven_polls_pepco_event_and_opts_in(simulator: HilSimulator, clock: FakeClock) -> None:
    event = simulator.publish_dr_event(start=clock.now() + timedelta(minutes=1), shed_kw=30.0)
    ven = OpenAdrVenClient(
        simulator.vtn.base_url,
        VenIdentity("ven-1", "Lab VEN", MarylandUtility.PEPCO),
        clock=clock,
    )
    ven.connect()
    accepted = ven.poll_events()
    assert accepted[0].event_id == event.event_id
    assert ven.machine.sessions[event.event_id].opt == OptType.OPT_IN
    assert simulator.vtn.created_events
    ven.opt_out(event.event_id)
    assert ven.machine.sessions[event.event_id].state == DrSessionState.OPTED_OUT


def test_pjm_event_is_accepted_by_pepco_ven(simulator: HilSimulator, clock: FakeClock) -> None:
    simulator.publish_dr_event(
        event_id="PJM-SYNC-9",
        utility=MarylandUtility.PJM,
        start=clock.now(),
        shed_kw=15.0,
        status=EventStatus.ACTIVE,
    )
    ven = OpenAdrVenClient(
        simulator.vtn.base_url,
        VenIdentity("ven-1", "Lab VEN", MarylandUtility.PEPCO),
        clock=clock,
        auto_opt_in=True,
    )
    ven.connect()
    ven.poll_events()
    plans = ven.tick()
    assert plans
    assert plans[0].event_id == "PJM-SYNC-9"
