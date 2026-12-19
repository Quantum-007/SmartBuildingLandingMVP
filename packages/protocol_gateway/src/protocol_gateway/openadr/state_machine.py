"""OpenADR opt-in / opt-out lifecycle for a Maryland VEN."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from protocol_gateway.exceptions import ValidationError
from protocol_gateway.openadr.models import DrEvent, EventStatus, OptType


class DrSessionState(str, Enum):
    IDLE = "idle"
    PENDING = "pending"
    OPTED_IN = "opted_in"
    OPTED_OUT = "opted_out"
    ACTIVE = "active"
    COMPLETED = "completed"


@dataclass
class EventSession:
    event: DrEvent
    state: DrSessionState = DrSessionState.PENDING
    opt: OptType | None = None
    history: list[str] = field(default_factory=list)

    def record(self, note: str) -> None:
        self.history.append(note)


class OpenAdrStateMachine:
    def __init__(self) -> None:
        self.sessions: dict[str, EventSession] = {}
        self.modifications: dict[str, int] = {}

    def ingest(self, event: DrEvent) -> EventSession:
        previous = self.modifications.get(event.event_id)
        if previous is not None and event.modification_number < previous:
            raise ValidationError(
                f"Stale modificationNumber {event.modification_number} for {event.event_id}"
            )
        self.modifications[event.event_id] = event.modification_number
        session = self.sessions.get(event.event_id)
        if event.status == EventStatus.CANCELLED:
            if session is None:
                session = EventSession(event=event, state=DrSessionState.COMPLETED)
                self.sessions[event.event_id] = session
            session.event = event
            session.state = DrSessionState.COMPLETED
            session.record("cancelled")
            return session
        if session is None:
            session = EventSession(event=event)
            session.record("received")
            self.sessions[event.event_id] = session
            return session
        session.event = event
        session.record(f"updated:{event.modification_number}")
        return session

    def opt_in(self, event_id: str) -> EventSession:
        session = self._require(event_id)
        if session.state in {DrSessionState.COMPLETED}:
            raise ValidationError("Cannot opt in to a completed event")
        session.opt = OptType.OPT_IN
        if session.state in {DrSessionState.PENDING, DrSessionState.OPTED_OUT, DrSessionState.IDLE}:
            session.state = DrSessionState.OPTED_IN
        session.record("optIn")
        return session

    def opt_out(self, event_id: str) -> EventSession:
        session = self._require(event_id)
        session.opt = OptType.OPT_OUT
        session.state = DrSessionState.OPTED_OUT
        session.record("optOut")
        return session

    def tick(self, now: datetime) -> list[EventSession]:
        changed: list[EventSession] = []
        for session in self.sessions.values():
            previous = session.state
            event = session.event
            if event.status == EventStatus.CANCELLED or session.state == DrSessionState.COMPLETED:
                session.state = DrSessionState.COMPLETED
            elif now >= event.end:
                session.state = DrSessionState.COMPLETED
            elif session.opt == OptType.OPT_OUT:
                session.state = DrSessionState.OPTED_OUT
            elif session.opt == OptType.OPT_IN and event.start <= now < event.end:
                session.state = DrSessionState.ACTIVE
            elif session.opt == OptType.OPT_IN:
                session.state = DrSessionState.OPTED_IN
            elif session.state == DrSessionState.PENDING:
                session.state = DrSessionState.PENDING
            if session.state != previous:
                session.record(f"{previous.value}->{session.state.value}")
                changed.append(session)
        return changed

    def active_events(self) -> list[DrEvent]:
        return [
            session.event
            for session in self.sessions.values()
            if session.state == DrSessionState.ACTIVE and session.opt == OptType.OPT_IN
        ]

    def _require(self, event_id: str) -> EventSession:
        try:
            return self.sessions[event_id]
        except KeyError as exc:
            raise ValidationError(f"Unknown OpenADR event {event_id}") from exc
