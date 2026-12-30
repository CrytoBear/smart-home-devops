# Smart room for ESP32 (MicroPython), made to run in the Wokwi simulator.
# DHT22 sensor -> temperature and humidity, red LED -> room is hot,
# blue LED -> stands in for the fan.
import json
import time

import dht
import machine
import network
from umqtt.simple import MQTTClient

WIFI_SSID = "Wokwi-GUEST"  # Wokwi's virtual WiFi, it has no password
WIFI_PASSWORD = ""
BROKER = "broker.hivemq.com"
TOPIC = "smarthome-hilmi-7k2q/room-01/"

HOT_THRESHOLD = 32
SEND_EVERY_MS = 3000  # the DHT22 needs at least 2 seconds between readings

sensor = dht.DHT22(machine.Pin(15))
hot_led = machine.Pin(26, machine.Pin.OUT, value=0)
fan_led = machine.Pin(25, machine.Pin.OUT, value=0)

last_reading = None  # (temperature, humidity)


def fan_state():
    return "on" if fan_led.value() else "off"


def publish_state(client):
    if last_reading is None:
        return
    temperature, humidity = last_reading
    message = json.dumps(
        {
            "temperature": temperature,
            "humidity": humidity,
            "fan": fan_state(),
            "source": "wokwi",
        }
    )
    client.publish(TOPIC + "telemetry", message)
    print("Sent", message)


def read_sensor():
    global last_reading
    try:
        sensor.measure()
    except OSError:
        print("Sensor did not answer")
        return False
    last_reading = (sensor.temperature(), sensor.humidity())
    hot_led.value(last_reading[0] >= HOT_THRESHOLD)
    return True


def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        print("Connecting to WiFi", end="")
        wlan.connect(WIFI_SSID, WIFI_PASSWORD)
        while not wlan.isconnected():
            print(".", end="")
            time.sleep_ms(250)
        print(" connected")


def connect_mqtt():
    client_id = b"smartroom-" + "".join("%02x" % b for b in machine.unique_id()).encode()
    client_id += b"-%d" % (time.ticks_ms() % 100000)
    client = MQTTClient(client_id, BROKER, keepalive=60)

    def on_command(topic, message):
        try:
            wanted = json.loads(message)["fan"]
        except (ValueError, KeyError, TypeError):
            return
        if wanted in ("on", "off"):
            fan_led.value(wanted == "on")
            print("Fan is now", wanted)
            publish_state(client)  # confirm to the dashboard straight away

    client.set_callback(on_command)
    client.connect()
    client.subscribe(TOPIC + "command")
    print("Connected to MQTT broker")
    return client


def run():
    connect_wifi()
    client = connect_mqtt()
    last_sent = time.ticks_add(time.ticks_ms(), -SEND_EVERY_MS)
    while True:
        client.check_msg()
        if time.ticks_diff(time.ticks_ms(), last_sent) >= SEND_EVERY_MS:
            last_sent = time.ticks_ms()
            if read_sensor():
                publish_state(client)
        time.sleep_ms(50)


while True:
    try:
        run()
    except OSError as error:
        print("Connection lost, trying again:", error)
        time.sleep(3)
