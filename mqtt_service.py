"""MQTT client wrapper: subscribes to all topics, survives reconnects, never crashes on bad data."""
import logging

import paho.mqtt.client as mqtt

import config
from sensor_store import parse_payload

log = logging.getLogger("mqtt_service")


class MqttService:
    def __init__(self, store, client=None):
        self.store = store
        self.connected = False
        self.errors = 0  # malformed / unsupported messages
        self.client = client or mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self.client.on_connect = self.on_connect
        self.client.on_disconnect = self.on_disconnect
        self.client.on_message = self.on_message

    def on_connect(self, client, userdata, flags, reason_code, properties=None):
        self.connected = not getattr(reason_code, "is_failure", reason_code != 0)
        if self.connected:
            for topic in config.TOPICS:  # re-subscribe after every (re)connect
                client.subscribe(topic)

    def on_disconnect(self, client, userdata, *args):
        self.connected = False

    def on_message(self, client, userdata, msg):
        self.handle_message(msg.topic, msg.payload)

    def handle_message(self, topic, payload):
        """Store a message; return True if accepted."""
        try:
            self.store.update(topic, parse_payload(topic, payload))
            return True
        except ValueError as exc:
            self.errors += 1
            log.warning("ignored message on %s: %s", topic, exc)
            return False

    def start(self):
        self.client.reconnect_delay_set(min_delay=1, max_delay=30)
        try:
            self.client.connect_async(config.MQTT_HOST, config.MQTT_PORT, config.MQTT_KEEPALIVE)
        except OSError as exc:
            log.warning("MQTT connect failed: %s", exc)
        self.client.loop_start()  # background thread; retries automatically

    def stop(self):
        self.client.loop_stop()
        self.client.disconnect()
