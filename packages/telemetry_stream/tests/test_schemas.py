from telemetry_stream.schemas import parse_frame
from pydantic import ValidationError
import pytest

from tests.conftest import inverter_frame, meter_frame, sensor_frame


def test_parse_building_sensor_frame():
    frame = parse_frame(sensor_frame())
    assert frame.frame_type.value == "building_sensor"
    assert frame.building_id == "bldg-1"


def test_parse_microgrid_meter_frame():
    frame = parse_frame(meter_frame())
    assert frame.meter_id == "meter-1"
    assert frame.neighborhood_block == "block-a"


def test_parse_inverter_status_frame():
    frame = parse_frame(inverter_frame(status="fault", fault_code="E12", severity="critical"))
    assert frame.status == "fault"
    assert frame.fault_code == "E12"


def test_rejects_unknown_frame_type():
    with pytest.raises(ValidationError):
        parse_frame({"frame_type": "camera", "building_id": "bldg-1"})


def test_rejects_invalid_power_factor():
    with pytest.raises(ValidationError):
        parse_frame(meter_frame(power_factor=1.4))


def test_rejects_missing_required_fields():
    payload = sensor_frame()
    del payload["device_id"]
    with pytest.raises(ValidationError):
        parse_frame(payload)
