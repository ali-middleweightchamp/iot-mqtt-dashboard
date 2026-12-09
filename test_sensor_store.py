import json

import pytest

from sensor_store import SensorStore, parse_payload

THERMO = b'{"temperature":22.93,"humidity":36.96}'
MOVEMENT = b'{"x":0.010,"y":0.007,"z":1.010,"roll":0.43,"pitch":0.49,"yaw":0.00}'


def test_parse_thermo():
    assert parse_payload("arduino/thermo", THERMO) == {"temperature": 22.93, "humidity": 36.96}


def test_parse_movement_has_six_values():
    assert set(parse_payload("arduino/movement", MOVEMENT)) == {"x", "y", "z", "roll", "pitch", "yaw"}


def test_parse_buttons_and_knob():
    assert parse_payload("arduino/buttons", '{"A":false,"B":true,"C":false}')["B"] is True
    assert parse_payload("arduino/knob", '{"value":5,"pressed":false}')["value"] == 5


def test_distance_bare_number():
    assert parse_payload("arduino/distance", "42.5") == {"value": 42.5}


@pytest.mark.parametrize("payload", [b"not json", b"", b"[1,2]", b"{}", b"\xff\xfe", b"true", None])
def test_invalid_payloads_rejected(payload):
    with pytest.raises(ValueError):
        parse_payload("arduino/thermo", payload)


def test_unsupported_topic_rejected():
    with pytest.raises(ValueError):
        parse_payload("arduino/unknown", THERMO)


def test_store_update_and_get():
    store = SensorStore()
    assert store.get("arduino/thermo") is None
    store.update("arduino/thermo", json.loads(THERMO))
    item = store.get("arduino/thermo")
    assert item["values"]["temperature"] == 22.93 and item["updated"] > 0


def test_store_snapshot_is_a_copy():
    store = SensorStore()
    store.update("arduino/knob", {"value": 1})
    store.snapshot()["arduino/knob"]["values"]["value"] = 99
    assert store.get("arduino/knob")["values"]["value"] == 1


def test_history_is_recorded_and_capped(monkeypatch):
    import config
    monkeypatch.setattr(config, "HISTORY_SIZE", 3)
    store = SensorStore()
    for i in range(5):
        store.update("arduino/knob", {"value": i})
    values = [p["values"]["value"] for p in store.history()["arduino/knob"]]
    assert values == [2, 3, 4]
