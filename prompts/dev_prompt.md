# Development rules for the IoT dashboard
- Python 3.12, Flask, paho-mqtt 2.x (use `mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)`).
- Broker host/port and topic list come from `config.py`; never hard-code them.
- Subscribe to all topics in `config.TOPICS` inside `on_connect` (so subscriptions survive reconnects).
- Use `loop_start()` and automatic reconnect; expose connection status via the API.
- Parse payloads with `json`; malformed or unsupported-topic messages must be ignored without crashing.
- Protect shared sensor data with `threading.Lock`.
- The dashboard page polls `/api/sensors` with `fetch` (or uses SSE); no manual refresh.
- The app must start and serve pages when no sensor data exists.
- Keep MQTT logic importable and testable without a real broker.

## Confirmed MQTT payloads (JSON, measured with mqtt_probe.py)
- arduino/thermo:   {"temperature": float, "humidity": float}   (about 22.9 C, 37 %)
- arduino/knob:     {"value": int, "pressed": bool}
- arduino/movement: {"x","y","z": float (accel, g), "roll","pitch","yaw": float (degrees)}
- arduino/buttons:  {"A": bool, "B": bool, "C": bool}
- arduino/distance: format not confirmed (no messages seen); accept a JSON object or a bare number.

## Module layout
- sensor_store.py: parse_payload(topic, payload) and thread-safe SensorStore
- mqtt_service.py: MqttService (callbacks, reconnect, status)
- app.py: Flask routes /, /api/sensors, /api/status
