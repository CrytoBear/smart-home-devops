import pytest


def test_dashboard_page_opens(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Smart Home" in response.data


def test_health_follows_the_mqtt_connection(client, link):
    assert client.get("/health").status_code == 200
    link.connected = False
    assert client.get("/health").status_code == 503


def test_reading_reaches_the_api(client, send):
    send(29.5, humidity=70, fan="on")
    body = client.get("/api/rooms/room-02").get_json()
    assert body["temperature"] == 29.5
    assert body["humidity"] == 70
    assert body["status"] == "WARM"
    assert body["fan"] == "on"
    assert body["online"] is True


def test_room_without_readings_shows_no_data(client):
    rooms = client.get("/api/rooms").get_json()
    assert len(rooms) == 4
    assert {r["status"] for r in rooms} == {"NO DATA"}


def test_room_goes_offline_when_it_stops_sending(client, send, clock):
    send(20)
    clock.now += 16
    assert client.get("/api/rooms/room-02").get_json()["online"] is False


def test_one_alert_each_time_a_room_becomes_hot(client, send):
    for temperature in (30, 33, 34, 35, 28, 32.5):
        send(temperature)
    alerts = client.get("/api/alerts").get_json()
    assert [a["temperature"] for a in alerts] == [32.5, 33]


def test_history_is_oldest_first(client, send):
    for temperature in (26, 27, 28):
        send(temperature)
    history = client.get("/api/rooms/room-02/history").get_json()
    assert [r["temperature"] for r in history] == [26, 27, 28]


def test_fan_command_is_sent(client, link):
    response = client.post("/api/rooms/room-02/command", json={"fan": "on"})
    assert response.status_code == 202
    assert link.sent == [("room-02", "on")]


@pytest.mark.parametrize("body", [{}, {"fan": "explode"}, ["on"], None])
def test_wrong_command_is_refused(client, link, body):
    assert client.post("/api/rooms/room-02/command", json=body).status_code == 400
    assert link.sent == []


def test_command_fails_clearly_without_broker(client, link):
    link.connected = False
    assert client.post("/api/rooms/room-02/command", json={"fan": "off"}).status_code == 503


def test_unknown_room_is_404(client):
    assert client.get("/api/rooms/room-99").status_code == 404
    assert client.post("/api/rooms/room-99/command", json={"fan": "off"}).status_code == 404
