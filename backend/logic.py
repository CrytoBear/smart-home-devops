
import json

VALID_FAN_STATES = ("on", "off")
OFFLINE_AFTER = 15
WARM_MARGIN = 4


def read_number(data, name, low, high):
    value = data.get(name)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    if not low <= value <= high:
        raise ValueError(f"{name} must be between {low} and {high}")
    return round(value, 1)


def parse_telemetry(payload):
    try:
        data = json.loads(payload)
    except (ValueError, UnicodeDecodeError) as error:
        raise ValueError("payload is not valid JSON") from error
    if not isinstance(data, dict):
        raise ValueError("payload must be a JSON object")
    if data.get("fan") not in VALID_FAN_STATES:
        raise ValueError("fan must be on or off")

    return {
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
    was_hot = previous is not None and previous >= threshold
    return temperature >= threshold and not was_hot


def is_online(last_seen, now):
    return now - last_seen <= OFFLINE_AFTER
