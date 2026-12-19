"""OpenADR 2.0b XML encode/decode with structural validation."""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from xml.etree import ElementTree as ET

from protocol_gateway.exceptions import ValidationError
from protocol_gateway.openadr.models import DrEvent, EventSignal, EventStatus, SignalType
from protocol_gateway.types import UTILITY_MARKET_CONTEXT, MarylandUtility

_DURATION = re.compile(
    r"^P(?:(?P<days>\d+)D)?(?:T(?:(?P<hours>\d+)H)?(?:(?P<minutes>\d+)M)?(?:(?P<seconds>\d+)S)?)?$"
)


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_duration(value: str) -> timedelta:
    match = _DURATION.match(value.strip())
    if not match:
        raise ValidationError(f"Invalid OpenADR duration {value!r}")
    parts = {key: int(raw) if raw else 0 for key, raw in match.groupdict().items()}
    duration = timedelta(
        days=parts["days"],
        hours=parts["hours"],
        minutes=parts["minutes"],
        seconds=parts["seconds"],
    )
    if duration.total_seconds() <= 0:
        raise ValidationError("OpenADR duration must be positive")
    return duration


def parse_datetime(value: str) -> datetime:
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as exc:
        raise ValidationError(f"Invalid OpenADR timestamp {value!r}") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def utility_for_context(market_context: str) -> MarylandUtility | None:
    for utility, context in UTILITY_MARKET_CONTEXT.items():
        if market_context.rstrip("/") == context.rstrip("/"):
            return utility
    lowered = market_context.lower()
    if "pepco" in lowered:
        return MarylandUtility.PEPCO
    if "bge" in lowered:
        return MarylandUtility.BGE
    if "pjm" in lowered:
        return MarylandUtility.PJM
    return None


def parse_distribute_event(xml_text: str) -> list[DrEvent]:
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise ValidationError(f"OpenADR XML is not well-formed: {exc}") from exc
    if local_name(root.tag) not in {"oadrDistributeEvent", "oadrPayload", "DistributeEvent"}:
        # Accept a bare eiEvent document for HIL simplicity.
        if local_name(root.tag) != "eiEvent":
            events = [node for node in root.iter() if local_name(node.tag) == "eiEvent"]
            if not events:
                raise ValidationError("OpenADR payload does not contain eiEvent")
        else:
            events = [root]
    else:
        events = [node for node in root.iter() if local_name(node.tag) == "eiEvent"]
    return [validate_event(_parse_event(node)) for node in events]


def _parse_event(node: ET.Element) -> DrEvent:
    descriptor = _child(node, "eventDescriptor")
    event_id = _text(_child(descriptor, "eventID"))
    modification = int(_text(_child(descriptor, "modificationNumber")))
    market_context = _text(_child(descriptor, "marketContext"))
    status = EventStatus(_text(_child(descriptor, "eventStatus")))
    priority_node = _optional_child(descriptor, "priority")
    test_node = _optional_child(descriptor, "testEvent")
    response_required = _optional_text(descriptor, "oadrResponseRequired") or "always"

    period = _child(node, "eiActivePeriod")
    properties = _child(period, "properties")
    start = parse_datetime(_nested_text(properties, "dtstart", "date-time"))
    duration = parse_duration(_nested_text(properties, "duration", "duration"))

    signals_parent = _child(node, "eiEventSignals")
    signals: list[EventSignal] = []
    for signal_node in signals_parent:
        if local_name(signal_node.tag) != "eiEventSignal":
            continue
        signal_id = _optional_text(signal_node, "signalID") or f"{event_id}-sig"
        signal_name = _text(_child(signal_node, "signalName"))
        signal_type = SignalType(_text(_child(signal_node, "signalType")))
        current = _current_value(signal_node)
        signals.append(
            EventSignal(
                signal_id=signal_id,
                signal_name=signal_name,
                signal_type=signal_type,
                current_value=current,
            )
        )
    return DrEvent(
        event_id=event_id,
        modification_number=modification,
        market_context=market_context,
        status=status,
        start=start,
        duration=duration,
        signals=tuple(signals),
        utility=utility_for_context(market_context),
        response_required=response_required,
        priority=int(_text(priority_node)) if priority_node is not None else 1,
        test_event=bool(test_node is not None and _text(test_node).lower() in {"true", "1"}),
    )


def validate_event(event: DrEvent) -> DrEvent:
    if not event.event_id.strip():
        raise ValidationError("eventID is required")
    if event.modification_number < 0:
        raise ValidationError("modificationNumber cannot be negative")
    if not event.market_context.strip():
        raise ValidationError("marketContext is required")
    if event.utility is None:
        raise ValidationError(f"Unsupported Maryland marketContext {event.market_context}")
    if not event.signals:
        raise ValidationError("eiEvent must contain at least one signal")
    if event.end <= event.start:
        raise ValidationError("event end must be after start")
    for signal in event.signals:
        if signal.current_value != signal.current_value:
            raise ValidationError("signal value cannot be NaN")
        if signal.current_value < 0:
            raise ValidationError("load-shed signal values must be non-negative")
    return event


def encode_distribute_event(events: list[DrEvent], request_id: str = "req-1", vtn_id: str = "vtn-md") -> str:
    root = ET.Element("oadrDistributeEvent")
    ET.SubElement(root, "requestID").text = request_id
    ET.SubElement(root, "vtnID").text = vtn_id
    for event in events:
        root.append(_encode_event(event))
    return ET.tostring(root, encoding="unicode")


def encode_created_event(ven_id: str, event_id: str, modification_number: int, opt: str, response_code: int = 200) -> str:
    root = ET.Element("oadrCreatedEvent")
    ET.SubElement(root, "venID").text = ven_id
    response = ET.SubElement(root, "eiCreatedEvent")
    ET.SubElement(response, "responseCode").text = str(response_code)
    event_responses = ET.SubElement(response, "eventResponses")
    item = ET.SubElement(event_responses, "eventResponse")
    ET.SubElement(item, "responseCode").text = str(response_code)
    qualified = ET.SubElement(item, "qualifiedEventID")
    ET.SubElement(qualified, "eventID").text = event_id
    ET.SubElement(qualified, "modificationNumber").text = str(modification_number)
    ET.SubElement(item, "optType").text = opt
    return ET.tostring(root, encoding="unicode")


def _encode_event(event: DrEvent) -> ET.Element:
    node = ET.Element("eiEvent")
    descriptor = ET.SubElement(node, "eventDescriptor")
    ET.SubElement(descriptor, "eventID").text = event.event_id
    ET.SubElement(descriptor, "modificationNumber").text = str(event.modification_number)
    ET.SubElement(descriptor, "marketContext").text = event.market_context
    ET.SubElement(descriptor, "eventStatus").text = event.status.value
    ET.SubElement(descriptor, "priority").text = str(event.priority)
    period = ET.SubElement(node, "eiActivePeriod")
    properties = ET.SubElement(period, "properties")
    dtstart = ET.SubElement(properties, "dtstart")
    ET.SubElement(dtstart, "date-time").text = event.start.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    duration = ET.SubElement(properties, "duration")
    ET.SubElement(duration, "duration").text = _format_duration(event.duration)
    signals = ET.SubElement(node, "eiEventSignals")
    for signal in event.signals:
        item = ET.SubElement(signals, "eiEventSignal")
        ET.SubElement(item, "signalID").text = signal.signal_id
        ET.SubElement(item, "signalName").text = signal.signal_name
        ET.SubElement(item, "signalType").text = signal.signal_type.value
        current = ET.SubElement(item, "currentValue")
        payload = ET.SubElement(current, "payloadFloat")
        ET.SubElement(payload, "value").text = str(signal.current_value)
    return node


def _format_duration(duration: timedelta) -> str:
    seconds = int(duration.total_seconds())
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    text = "PT"
    if hours:
        text += f"{hours}H"
    if minutes:
        text += f"{minutes}M"
    if secs or text == "PT":
        text += f"{secs}S"
    return text


def _current_value(signal_node: ET.Element) -> float:
    current = _optional_child(signal_node, "currentValue")
    if current is None:
        raise ValidationError("eiEventSignal missing currentValue")
    for node in current.iter():
        if local_name(node.tag) in {"value", "currentValue"} and node.text and node is not current:
            return float(node.text)
    if current.text and current.text.strip():
        return float(current.text)
    raise ValidationError("Unable to parse signal currentValue")


def _nested_text(parent: ET.Element, outer: str, inner: str) -> str:
    node = _child(parent, outer)
    nested = _optional_child(node, inner)
    return _text(nested if nested is not None else node)


def _child(node: ET.Element, name: str) -> ET.Element:
    found = _optional_child(node, name)
    if found is None:
        raise ValidationError(f"Missing OpenADR element {name}")
    return found


def _optional_child(node: ET.Element, name: str) -> ET.Element | None:
    for child in node:
        if local_name(child.tag) == name:
            return child
    return None


def _text(node: ET.Element) -> str:
    if node.text is None or not node.text.strip():
        # Some payloads wrap the value in a nested element.
        for child in node:
            if child.text and child.text.strip():
                return child.text.strip()
        raise ValidationError(f"OpenADR element {local_name(node.tag)} is empty")
    return node.text.strip()


def _optional_text(node: ET.Element, name: str) -> str | None:
    child = _optional_child(node, name)
    if child is None:
        return None
    return _text(child)
