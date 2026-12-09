"""Thread-safe storage and parsing of sensor messages."""
import json
import threading
import time
from collections import deque

import config


def parse_payload(topic, payload):
    """Return a dict of sensor values; raise ValueError for bad input."""
    if topic not in config.TOPICS:
        raise ValueError(f"unsupported topic: {topic}")
    if isinstance(payload, (bytes, bytearray)):
        try:
            payload = payload.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("payload is not valid UTF-8") from exc
    try:
        data = json.loads(payload)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError("payload is not valid JSON") from exc
    if isinstance(data, (int, float)) and not isinstance(data, bool):
        data = {"value": data}  # bare number (format of arduino/distance is unconfirmed)
    if not isinstance(data, dict) or not data:
        raise ValueError("payload must be a non-empty JSON object")
    return data


class SensorStore:
    def __init__(self):
        self._lock = threading.Lock()
        self._data = {}
        self._history = {}

    def update(self, topic, values):
        with self._lock:
            now = time.time()
            self._data[topic] = {"values": dict(values), "updated": now}
            self._history.setdefault(topic, deque(maxlen=config.HISTORY_SIZE)).append(
                {"t": now, "values": dict(values)})

    def get(self, topic):
        with self._lock:
            item = self._data.get(topic)
            return None if item is None else {"values": dict(item["values"]), "updated": item["updated"]}

    def snapshot(self):
        with self._lock:
            return {t: {"values": dict(i["values"]), "updated": i["updated"]} for t, i in self._data.items()}

    def history(self):
        with self._lock:
            return {t: list(h) for t, h in self._history.items()}
