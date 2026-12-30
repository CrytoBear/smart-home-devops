"""Connects the backend to the MQTT broker."""

import json
import logging

import paho.mqtt.client as mqtt

log = logging.getLogger("mqtt")

TOPIC_PREFIX = "smarthome-hilmi-7k2q"


class MqttLink:
    def __init__(self, host, on_telemetry):
        self.host = host
        self.on_telemetry = on_telemetry
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message

    def start(self):
        # connect_async + loop_start reconnects by itself if the broker restarts
        self.client.connect_async(self.host, 1883)
        self.client.loop_start()

    def is_connected(self):
        return self.client.is_connected()

    def send_fan_command(self, room_id, fan):
        """Return True if the command was handed to the broker."""
        if not self.is_connected():
            return False
        topic = f"{TOPIC_PREFIX}/{room_id}/command"
        result = self.client.publish(topic, json.dumps({"fan": fan}))
        return result.rc == mqtt.MQTT_ERR_SUCCESS

    def _on_connect(self, client, _userdata, _flags, reason_code, _properties):
        log.info("connected to %s: %s", self.host, reason_code)
        # Subscribing here means it is repeated after every reconnect
        client.subscribe(f"{TOPIC_PREFIX}/+/telemetry")

    def _on_message(self, _client, _userdata, message):
        room_id = message.topic.split("/")[1]
        try:
            self.on_telemetry(room_id, message.payload)
        except ValueError as error:
            log.warning("ignored message from %s: %s", room_id, error)
        except Exception:
            # One bad message must not stop the MQTT thread
            log.exception("could not save message from %s", room_id)
