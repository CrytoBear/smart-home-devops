import json

from logic import parse_telemetry
from simulator import COOLEST, HOTTEST, SimulatedRoom


def make_room(temperature=30):
    return SimulatedRoom("room-02", temperature=temperature, humidity=60, speed=0.5)


def test_simulator_messages_are_accepted_by_the_backend():
    reading = parse_telemetry(make_room(30.04).telemetry())
    assert reading == {"temperature": 30, "humidity": 60, "fan": "off", "source": "simulator"}


def test_room_warms_up_and_the_fan_cools_it():
    room = make_room(30)
    room.step()
    warmer = room.temperature
    assert warmer > 30
    room.handle_command(json.dumps({"fan": "on"}))
    room.step()
    assert room.temperature < warmer


def test_temperature_stays_in_a_realistic_range():
    room = make_room()
    for _ in range(2000):
        room.step()
        assert COOLEST <= room.temperature <= HOTTEST
        assert 45 <= room.humidity <= 85


def test_bad_command_is_ignored():
    room = make_room()
    for payload in (b"rubbish", b"[]", b'{"fan": "explode"}'):
        room.handle_command(payload)
    assert room.fan == "off"
