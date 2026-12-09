from unittest.mock import MagicMock

import config
from mqtt_service import MqttService
from sensor_store import SensorStore


def make():
    store = SensorStore()
    return store, MqttService(store, client=MagicMock())


def test_valid_message_is_stored():
    store, svc = make()
    assert svc.handle_message("arduino/thermo", b'{"temperature":22.9,"humidity":37}')
    assert store.get("arduino/thermo")["values"]["humidity"] == 37


def test_malformed_message_ignored_and_counted():
    store, svc = make()
    assert not svc.handle_message("arduino/thermo", b"garbage")
    assert svc.errors == 1 and store.snapshot() == {}


def test_unsupported_topic_ignored():
    store, svc = make()
    assert not svc.handle_message("other/topic", b'{"a":1}')
    assert store.snapshot() == {}


def test_subscribes_to_all_topics_on_every_connect():
    _, svc = make()
    client = MagicMock()
    for _ in range(2):  # simulates a reconnect
        svc.on_connect(client, None, None, 0, None)
    subscribed = [c.args[0] for c in client.subscribe.call_args_list]
    assert subscribed.count("arduino/thermo") == 2
    assert set(subscribed) == set(config.TOPICS)
    assert svc.connected


def test_disconnect_updates_status():
    _, svc = make()
    svc.on_connect(MagicMock(), None, None, 0, None)
    svc.on_disconnect(MagicMock(), None, None, 0, None)
    assert svc.connected is False


def test_on_message_callback_routes_to_store():
    store, svc = make()
    msg = MagicMock(topic="arduino/knob", payload=b'{"value":3,"pressed":true}')
    svc.on_message(None, None, msg)
    assert store.get("arduino/knob")["values"]["pressed"] is True


def test_start_uses_async_connect_and_loop():
    _, svc = make()
    svc.start()
    svc.client.connect_async.assert_called_once()
    svc.client.loop_start.assert_called_once()
