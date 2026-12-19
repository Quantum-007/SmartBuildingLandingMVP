"""IEEE 2030.5 XML helpers for DERProgram / DERControl documents."""

from __future__ import annotations

from xml.etree import ElementTree as ET

from protocol_gateway.exceptions import ValidationError
from protocol_gateway.ieee2030_5.curves import default_freq_watt_curve, default_volt_var_curve
from protocol_gateway.ieee2030_5.models import CurvePoint, DerControl, DerControlMode, DerCurve


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_der_controls(xml_text: str) -> list[DerControl]:
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise ValidationError(f"IEEE 2030.5 XML is not well-formed: {exc}") from exc
    controls: list[DerControl] = []
    nodes = [root] if local_name(root.tag) == "DERControl" else [
        node for node in root.iter() if local_name(node.tag) == "DERControl"
    ]
    if not nodes:
        raise ValidationError("No DERControl elements found")
    for node in nodes:
        controls.append(_parse_control(node))
    return controls


def encode_der_control_list(controls: list[DerControl]) -> str:
    root = ET.Element("DERControlList")
    for control in controls:
        root.append(_encode_control(control))
    return ET.tostring(root, encoding="unicode")


def encode_curve(curve: DerCurve) -> ET.Element:
    node = ET.Element("DERCurve")
    ET.SubElement(node, "mRID").text = curve.curve_id
    ET.SubElement(node, "xUnit").text = curve.x_unit
    ET.SubElement(node, "yUnit").text = curve.y_unit
    ET.SubElement(node, "yRefType").text = str(curve.y_ref)
    for point in curve.points:
        item = ET.SubElement(node, "CurveData")
        ET.SubElement(item, "xvalue").text = str(point.x)
        ET.SubElement(item, "yvalue").text = str(point.y)
    return node


def parse_curve(node: ET.Element, mode: DerControlMode) -> DerCurve:
    points: list[CurvePoint] = []
    for child in node:
        if local_name(child.tag) != "CurveData":
            continue
        x = float(_text(child, "xvalue"))
        y = float(_text(child, "yvalue"))
        points.append(CurvePoint(x, y))
    return DerCurve(
        curve_id=_optional_text(node, "mRID") or "curve",
        mode=mode,
        x_unit=_optional_text(node, "xUnit") or "",
        y_unit=_optional_text(node, "yUnit") or "",
        points=tuple(points),
    )


def _parse_control(node: ET.Element) -> DerControl:
    control_id = _optional_text(node, "mRID") or "derc"
    der_id = _optional_text(node, "derID") or "der-1"
    primacy = int(_optional_text(node, "primacy") or "1")
    mode_name = _optional_text(node, "opMode")
    if not mode_name:
        raise ValidationError("DERControl missing opMode")
    try:
        mode = DerControlMode(mode_name)
    except ValueError as exc:
        raise ValidationError(f"Unsupported DER opMode {mode_name}") from exc
    value_text = _optional_text(node, "value")
    value = float(value_text) if value_text is not None else None
    curve = None
    for child in node:
        if local_name(child.tag) == "DERCurve":
            curve = parse_curve(child, mode)
    if mode in {DerControlMode.VOLT_VAR, DerControlMode.FREQ_WATT} and curve is None:
        curve = default_volt_var_curve() if mode == DerControlMode.VOLT_VAR else default_freq_watt_curve()
    if mode in {DerControlMode.FIXED_W, DerControlMode.MAX_LIM_W, DerControlMode.TARGET_W} and value is None:
        raise ValidationError(f"{mode.value} requires a numeric value")
    return DerControl(control_id=control_id, der_id=der_id, mode=mode, value=value, curve=curve, primacy=primacy)


def _encode_control(control: DerControl) -> ET.Element:
    node = ET.Element("DERControl")
    ET.SubElement(node, "mRID").text = control.control_id
    ET.SubElement(node, "derID").text = control.der_id
    ET.SubElement(node, "primacy").text = str(control.primacy)
    ET.SubElement(node, "opMode").text = control.mode.value
    if control.value is not None:
        ET.SubElement(node, "value").text = str(control.value)
    if control.curve is not None:
        node.append(encode_curve(control.curve))
    return node


def _text(node: ET.Element, name: str) -> str:
    value = _optional_text(node, name)
    if value is None:
        raise ValidationError(f"Missing IEEE 2030.5 element {name}")
    return value


def _optional_text(node: ET.Element, name: str) -> str | None:
    for child in node:
        if local_name(child.tag) == name and child.text is not None:
            return child.text.strip()
    return None
