"""MQTT broker parameters and topics (shared by the app, the probe and the agent)."""
import os

MQTT_HOST = os.environ.get("MQTT_HOST", "192.168.232.253")
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))
MQTT_KEEPALIVE = 60

TOPICS = [
    "arduino/thermo",
    "arduino/distance",
    "arduino/knob",
    "arduino/movement",
    "arduino/buttons",
]
HISTORY_SIZE = 120  # samples kept per topic for the charts
