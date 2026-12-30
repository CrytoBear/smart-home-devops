import json

import pytest

from logic import is_new_alert, parse_telemetry, room_status

GOOD = {"temperature": 28.5, "humidity": 61, "fan": "off", "source": "wokwi"}


def test_valid_payload_is_accepted():
    assert parse_telemetry(json.dumps(GOOD).encode()) == GOOD


@pytest.mark.parametrize("payload", [b"not json", b"\xff\xfe", b"[1, 2]"])
def test_payload_that_is_not_a_json_object_is_rejected(payload):
    with pytest.raises(ValueError):
        parse_telemetry(payload)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("temperature", None),
        ("temperature", "28"),
        ("temperature", True),
        ("temperature", 81),
        ("temperature", -41),
        ("temperature", float("nan")),
        ("humidity", None),
        ("humidity", 101),
        ("humidity", -1),
        ("fan", None),
        ("fan", "broken"),
    ],
)
def test_wrong_value_is_rejected(name, value):
    with pytest.raises(ValueError):
        parse_telemetry(json.dumps({**GOOD, name: value}))


@pytest.mark.parametrize(
    ("temperature", "expected"),
    [(20, "NORMAL"), (27.9, "NORMAL"), (28, "WARM"), (31.9, "WARM"), (32, "HOT"), (40, "HOT")],
)
def test_status_changes_at_the_right_temperature(temperature, expected):
    assert room_status(temperature, threshold=32) == expected


def test_alert_only_when_crossing_the_threshold():
    assert is_new_alert(31, 32, 32)
    assert is_new_alert(None, 35, 32)
    assert not is_new_alert(33, 34, 32)
    assert not is_new_alert(25, 30, 32)
