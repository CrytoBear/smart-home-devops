"""Flask application: REST API and dashboard page."""

import time

from flask import Flask, jsonify, request

from logic import VALID_FAN_STATES, is_new_alert, is_online, parse_telemetry, room_status

ROOMS = {
    "room-01": "Living room (ESP32)",
    "room-02": "Bedroom",
    "room-03": "Kitchen",
    "room-04": "Study room",
    "room-05": "Guest room",
}


class RoomService:
    def __init__(self, storage, threshold=32, clock=time.time):
        self.storage = storage
        self.threshold = threshold
        self.clock = clock

    def save_telemetry(self, room_id, payload):
        if room_id not in ROOMS:
            raise ValueError("unknown room")
        reading = parse_telemetry(payload)
        previous = self.storage.latest(room_id)
        now = self.clock()
        self.storage.add_reading(room_id, reading, now)
        previous_temperature = previous["temperature"] if previous else None
        if is_new_alert(previous_temperature, reading["temperature"], self.threshold):
            self.storage.add_alert(room_id, reading["temperature"], now)

    def describe(self, room_id):
        result = {"id": room_id, "name": ROOMS[room_id], "threshold": self.threshold}
        latest = self.storage.latest(room_id)
        if latest is None:
            return {**result, "status": "NO DATA", "online": False,
                    "temperature": None, "humidity": None, "fan": None,
                    "source": None, "last_seen": None}
        return {
            **result,
            "status": room_status(latest["temperature"], self.threshold),
            "online": is_online(latest["created_at"], self.clock()),
            "temperature": latest["temperature"],
            "humidity": latest["humidity"],
            "fan": latest["fan"],
            "source": latest["source"],
            "last_seen": latest["created_at"],
        }


def create_app(service, link):
    app = Flask(__name__, static_url_path="")

    def not_found():
        return jsonify(error="unknown room"), 404

    @app.get("/")
    def dashboard():
        return app.send_static_file("index.html")

    @app.get("/health")
    def health():
        connected = link.is_connected()
        body = jsonify(status="ok" if connected else "error", mqtt_connected=connected)
        return body, 200 if connected else 503

    @app.get("/api/rooms")
    def list_rooms():
        return jsonify([service.describe(room_id) for room_id in ROOMS])

    @app.get("/api/rooms/<room_id>")
    def one_room(room_id):
        if room_id not in ROOMS:
            return not_found()
        return jsonify(service.describe(room_id))

    @app.get("/api/rooms/<room_id>/history")
    def history(room_id):
        if room_id not in ROOMS:
            return not_found()
        return jsonify(service.storage.history(room_id, 60))

    @app.get("/api/alerts")
    def alerts():
        rows = service.storage.alerts(10)
        return jsonify([{**row, "name": ROOMS.get(row["room_id"], row["room_id"])} for row in rows])

    @app.post("/api/rooms/<room_id>/command")
    def command(room_id):
        if room_id not in ROOMS:
            return not_found()
        body = request.get_json(silent=True)
        fan = body.get("fan") if isinstance(body, dict) else None
        if fan not in VALID_FAN_STATES:
            return jsonify(error="fan must be on or off"), 400
        if not link.send_fan_command(room_id, fan):
            return jsonify(error="MQTT broker is not connected"), 503
        # 202: sent. The room confirms it in its next telemetry message.
        return jsonify(sent=True, fan=fan), 202

    return app
