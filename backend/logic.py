"""Rules of the system. No network or database here, so it is easy to test."""

import json

VALID_FAN_STATES = ("on", "off")
OFFLINE_AFTER = 15  # seconds without a reading
WARM_MARGIN = 4  # a room is WARM from this many degrees below the HOT line


def read_number(data, name, low, high):
    value = data.get(name)
    # bool counts as a number in Python, so it is rejected separately
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    if not low <= value <= high:
        raise ValueError(f"{name} must be between {low} and {high}")
    return round(value, 1)


def parse_telemetry(payload):
    """Turn a raw MQTT payload into a clean reading, or raise ValueError."""
    try:
        data = json.loads(payload)
    except (ValueError, UnicodeDecodeError) as error:
        raise ValueError("payload is not valid JSON") from error
    if not isinstance(data, dict):
        raise ValueError("payload must be a JSON object")
    if data.get("fan") not in VALID_FAN_STATES:
        raise ValueError("fan must be on or off")

    return {
        # The DHT22 sensor can measure -40 to 80 C and 0 to 100 %
        "temperature": read_number(data, "temperature", -40, 80),
        "humidity": read_number(data, "humidity", 0, 100),
        "fan": data["fan"],
        "source": str(data.get("source", "unknown"))[:20],
    }


def room_status(temperature, threshold):
    if temperature >= threshold:
        return "HOT"
    if temperature >= threshold - WARM_MARGIN:
        return "WARM"
    return "NORMAL"


def is_new_alert(previous, temperature, threshold):
    """Alert only when the temperature crosses the line, not on every hot reading."""
    was_hot = previous is not None and previous >= threshold
    return temperature >= threshold and not was_hot


def is_online(last_seen, now):
    return now - last_seen <= OFFLINE_AFTER
