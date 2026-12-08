from modules import seven_g_simulator


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def test_seven_g_simulator_client_calls_expected_endpoints(monkeypatch):
    posts = []
    gets = []

    def fake_post(url, *, json, timeout):
        posts.append((url, json, timeout))
        return FakeResponse({"ok": True})

    def fake_get(url, *, timeout):
        gets.append((url, timeout))
        return FakeResponse({"bangkok-01": {"ues": {}}})

    monkeypatch.setattr(seven_g_simulator.requests, "post", fake_post)
    monkeypatch.setattr(seven_g_simulator.requests, "get", fake_get)

    client = seven_g_simulator.SevenGSimulatorClient("http://localhost:8080/")
    assert client.create_cell("bangkok-01") == {"ok": True}
    assert client.attach_ue("bangkok-01", "ue-001") == {"ok": True}
    assert client.status() == {"bangkok-01": {"ues": {}}}
    assert posts[0][0] == "http://localhost:8080/v1/cells"
    assert posts[0][1] == {"cell_id": "bangkok-01", "config": {}}
    assert posts[1][0] == "http://localhost:8080/v1/cells/bangkok-01/attach"
    assert posts[1][1] == {"ue_id": "ue-001"}
    assert gets[0][0] == "http://localhost:8080/v1/status"
