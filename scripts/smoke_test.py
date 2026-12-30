import json
import sys
import time
import urllib.request

BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://localhost:8080"


def call(path, body=None):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(
        BASE + path, data=data, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=5) as response:
        return json.load(response)


def wait_for(description, check, seconds=60):
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            if check():
                print("PASS", description)
                return
        except OSError:
            pass  # still starting
        time.sleep(1)
    print("FAIL", description)
    sys.exit(1)


def simulated_rooms_online():
    rooms = {r["id"]: r for r in call("/api/rooms")}
    return all(rooms[i]["online"] for i in ("room-02", "room-03", "room-04"))


def fan_is(state):
    return call("/api/rooms/room-03")["fan"] == state


wait_for("backend is healthy and connected to MQTT", lambda: call("/health")["mqtt_connected"])
wait_for("readings travel simulator -> MQTT -> backend -> API", simulated_rooms_online)

call("/api/rooms/room-03/command", {"fan": "on"})
wait_for("fan-on command reaches the room and is confirmed", lambda: fan_is("on"), 15)
call("/api/rooms/room-03/command", {"fan": "off"})
wait_for("fan-off command reaches the room and is confirmed", lambda: fan_is("off"), 15)
print("All checks passed")
