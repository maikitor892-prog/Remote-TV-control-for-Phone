import secrets

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from adapters.roku import Roku
from backend.main import create
from backend.store import Store
from security.local import Network
from tests.e2e import TestNetwork as Local
from tests.simulator import simulator


@pytest.fixture
def env(tmp_path, monkeypatch):
    net = Local()
    db = Store(tmp_path)
    password = secrets.token_urlsafe(24)
    db.account("tester", password)
    with simulator() as tv:
        monkeypatch.setattr(Roku, "port", tv.server_port)
        with TestClient(
            create(db, net),
            base_url=net.url,
            client=("127.0.0.1", 1000),
            headers={"origin": net.url, "x-remote": "1"},
        ) as c:
            yield c, tv, {"name": "tester", "password": password}
    db.db.close()


def test_session_and_csrf(env):
    c, tv, account = env
    assert c.get("/api/state").status_code == 401
    assert c.post("/api/login", json={**account, "password": "bad"}).status_code == 401
    assert (
        c.post(
            "/api/login", json=account, headers={"origin": "http://invalid.example"}
        ).status_code
        == 403
    )
    assert (
        c.post(
            "/api/login", json=account, headers={"host": "untrusted.invalid"}
        ).status_code
        == 403
    )
    assert c.post("/api/login", json=account).status_code == 200
    assert (
        c.post("/api/discover", json={}, headers={"x-remote": "0"}).status_code == 403
    )
    assert c.post("/api/logout", json={}).status_code == 200
    assert c.get("/api/state").status_code == 401
    for _ in range(7):
        r = c.post("/api/login", json={})
    assert r.status_code == 429


def test_ws(env):
    c, _, account = env
    url = "ws://127.0.0.1:8765/events"
    with pytest.raises(WebSocketDisconnect), c.websocket_connect(url):
        pass
    c.post("/api/login", json=account)
    with c.websocket_connect(url) as ws:
        c.put("/api/profile", json={"favorites": ["ok"]})
        assert ws.receive_text() == "refresh"
        ws.send_text("forbidden")
        assert ws.receive()["code"] == 1008


def test_integration(env):
    c, tv, account = env
    c.post("/api/login", json=account)
    data = {"name": "TV", "protocol": "roku", "ip": "127.0.0.1", "consent": True}
    tv.code = 403
    assert c.post("/api/pair", json=data).status_code == 403
    tv.code = 200
    r = c.post("/api/pair", json=data)
    assert r.status_code == 200 and "private" not in r.json()
    assert "SIM" not in c.get("/api/state").text
    endpoint = "/api/devices/" + r.json()["id"]
    for key, value in (
        ("app", "../bad"),
        ("volume", "101"),
        ("power", ""),
        ("digit", "a"),
    ):
        assert (
            c.post(endpoint + "/command", json=dict(key=key, value=value)).status_code
            == 422
        )
    assert not tv.calls
    tv.code = 503
    assert c.post(endpoint + "/probe", json={}).status_code == 502
    assert not c.get("/api/state").json()["devices"][0]["online"]
    tv.code = 200
    assert c.post(endpoint + "/probe", json={}).json()["online"]
    assert c.post("/api/devices/all/command", json=dict(key="off")).json()["sent"] == 1
    assert tv.calls == ["/keypress/PowerOff"]
    assert c.delete(endpoint).status_code == 200


def test_network(monkeypatch):
    from ipaddress import IPv4Network

    import security.local as local

    monkeypatch.setattr(local, "interfaces", lambda: [])
    addr = next(IPv4Network("10.0.0.0/8").subnets(new_prefix=24))
    n = Network(str(addr[1]))
    assert n.target(str(addr[2]))
    for ip in (
        addr[0],
        addr[1],
        addr[-1],
        "127.0.0.1",
        "169.254.169.254",
        "203.0.113.1",
    ):
        with pytest.raises(local.HTTPException):
            n.target(str(ip))
