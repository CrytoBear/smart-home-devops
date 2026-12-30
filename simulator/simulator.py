"""Simulated rooms (room-02 to room-04). The data is NOT from real sensors."""

import json
import os
import random
import time

import paho.mqtt.client as mqtt

TOPIC_PREFIX = "smarthome-hilmi-7k2q"
HOTTEST = 36
COOLEST = 25


class SimulatedRoom:
    def __init__(self, room_id, temperature, humidity, speed):
        self.room_id = room_id
        self.temperature = temperature
        self.humidity = humidity
        self.speed = speed  # largest change per reading, in C
        self.fan = "off"
        self.warming = True

    def step(self):
        """Move time forward by one reading."""
        if self.temperature >= HOTTEST:
            self.warming = False  # the weather cools down
        elif self.temperature <= COOLEST:
            self.warming = True

        change = random.uniform(0.1, self.speed)
        if self.fan == "on" or not self.warming:
            change = -change
        self.temperature = max(COOLEST, min(HOTTEST, self.temperature + change))
        self.humidity = max(45, min(85, self.humidity + random.uniform(-1, 1)))

    def handle_command(self, payload):
        try:
            fan = json.loads(payload)["fan"]
        except (ValueError, KeyError, TypeError):
            return
        if fan in ("on", "off"):
            self.fan = fan

    def telemetry(self):
        return json.dumps(
            {
                "temperature": round(self.temperature, 1),
                "humidity": round(self.humidity, 1),
                "fan": self.fan,
                "source": "simulator",
            }
        )


def main():
    rooms = {
        "room-02": SimulatedRoom("room-02", temperature=30, humidity=65, speed=0.5),
        "room-03": SimulatedRoom("room-03", temperature=27, humidity=70, speed=0.4),
        "room-04": SimulatedRoom("room-04", temperature=26, humidity=60, speed=0.3),
        "room-05": SimulatedRoom("room-05", temperature=26, humidity=60, speed=0.3),
    }

    def publish(client, room):
        client.publish(f"{TOPIC_PREFIX}/{room.room_id}/telemetry", room.telemetry())

    def on_connect(client, _userdata, _flags, reason_code, _properties):
        print("connected to broker:", reason_code)
        client.subscribe(f"{TOPIC_PREFIX}/+/command")

    def on_message(client, _userdata, message):
        room = rooms.get(message.topic.split("/")[1])
        if room:
            room.handle_command(message.payload)
            print(f"{room.room_id} fan is now {room.fan}")
            publish(client, room)  # confirm straight away

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect_async(os.getenv("MQTT_HOST", "localhost"), 1883)
    client.loop_start()

    interval = float(os.getenv("SIM_INTERVAL", "3"))
    while True:
        for room in rooms.values():
            room.step()
            if client.is_connected():
                publish(client, room)
        time.sleep(interval)


if __name__ == "__main__":
    main()
