from app import app


def test_index_available():
    assert app.test_client().get("/").status_code == 200


def test_api_returns_json():
    response = app.test_client().get("/api/sensors")
    assert response.status_code == 200
    assert response.is_json
