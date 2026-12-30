"""Start point used by gunicorn: joins the storage, MQTT link and web app."""

import logging
import os

from app import RoomService, create_app
from mqtt_link import MqttLink
from storage import Storage

logging.basicConfig(level=logging.INFO)

service = RoomService(
    Storage(os.getenv("DB_PATH", "smarthome.db")),
    threshold=float(os.getenv("HOT_THRESHOLD", "32")),
)
link = MqttLink(os.getenv("MQTT_HOST", "localhost"), service.save_telemetry)
link.start()

app = create_app(service, link)
