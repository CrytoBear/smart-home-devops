"""Shared test setup. No Docker or MQTT broker is needed to run the tests."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "simulator")]

from app import RoomService, create_app  # noqa: E402
from storage import Storage  # noqa: E402


class FakeLink:
    """Stands in for the MQTT connection and remembers what was sent."""

    def __init__(self):
        self.connected = True
        self.sent = []

    def is_connected(self):
        return self.connected

    def send_fan_command(self, room_id, fan):
        if self.connected:
            self.sent.append((room_id, fan))
        return self.connected


class FakeClock:
    now = 1000.0

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def link():
    return FakeLink()


@pytest.fixture
def service(tmp_path, clock):
    return RoomService(Storage(str(tmp_path / "test.db")), threshold=32, clock=clock)


@pytest.fixture
def client(service, link):
    return create_app(service, link).test_client()


@pytest.fixture
def send(service):
    """Pretend a room sent a reading."""

    def _send(temperature, room_id="room-02", humidity=60, fan="off"):
        reading = {"temperature": temperature, "humidity": humidity, "fan": fan, "source": "test"}
        service.save_telemetry(room_id, json.dumps(reading).encode())

    return _send
