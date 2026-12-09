"""Task 1: listen to the Arduino topics and report payload structure.

Run from the network where the broker is reachable:
    .venv/bin/python mqtt_probe.py [seconds]
Saves raw messages to samples.json and prints a structure summary.
"""
import json
import sys
import time

import paho.mqtt.client as mqtt

import config

DURATION = int(sys.argv[1]) if len(sys.argv) > 1 else 30
samples = {t: [] for t in config.TOPICS}


def on_connect(client, userdata, flags, reason_code, properties):
    print("Connected, reason:", reason_code)
    for topic in config.TOPICS:
        client.subscribe(topic)


def on_message(client, userdata, msg):
    raw = msg.payload.decode("utf-8", errors="replace")
    print(f"{msg.topic}: {raw}")
    if msg.topic in samples and len(samples[msg.topic]) < 50:
        samples[msg.topic].append(raw)


def describe(value):
    if isinstance(value, dict):
        return {k: describe(v) for k, v in value.items()}
    return type(value).__name__


client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_connect = on_connect
client.on_message = on_message
client.connect(config.MQTT_HOST, config.MQTT_PORT, config.MQTT_KEEPALIVE)
client.loop_start()
time.sleep(DURATION)
client.loop_stop()
client.disconnect()

with open("samples.json", "w", encoding="utf-8") as f:
    json.dump(samples, f, indent=2, ensure_ascii=False)

print("\n=== Structure summary ===")
for topic, items in samples.items():
    if not items:
        print(f"{topic}: no messages")
        continue
    try:
        print(f"{topic}: JSON {describe(json.loads(items[-1]))}  (example: {items[-1]})")
    except json.JSONDecodeError:
        print(f"{topic}: plain text (example: {items[-1]!r})")
