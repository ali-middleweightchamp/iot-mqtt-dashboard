import pytest

import app as app_module


@pytest.fixture
def client():
    app_module.store._data.clear()
    app_module.store._history.clear()
    app_module.service.connected = False
    app_module.service.errors = 0
    return app_module.app.test_client()


def test_index_available(client):
    response = client.get("/")
    assert response.status_code == 200 and b"IoT Monitoring Dashboard" in response.data


def test_sensors_empty_when_no_data(client):
    response = client.get("/api/sensors")
    assert response.status_code == 200 and response.is_json and response.get_json() == {}


def test_sensors_returns_stored_data(client):
    app_module.service.handle_message("arduino/thermo", b'{"temperature":22.9,"humidity":37}')
    body = client.get("/api/sensors").get_json()
    assert body["arduino/thermo"]["values"]["temperature"] == 22.9


def test_status_reports_connection_and_topics(client):
    body = client.get("/api/status").get_json()
    assert body["mqtt_connected"] is False and len(body["topics"]) == 5
    app_module.service.connected = True
    assert client.get("/api/status").get_json()["mqtt_connected"] is True


def test_invalid_message_does_not_break_api(client):
    app_module.service.handle_message("arduino/thermo", b"junk")
    assert client.get("/api/status").get_json()["ignored_messages"] == 1
    assert client.get("/api/sensors").status_code == 200


def test_history_api(client):
    assert client.get("/api/history").get_json() == {}
    app_module.service.handle_message("arduino/thermo", b'{"temperature":22.9,"humidity":37}')
    body = client.get("/api/history").get_json()
    assert body["arduino/thermo"][0]["values"]["temperature"] == 22.9
