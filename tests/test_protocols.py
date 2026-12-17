import json
from unittest.mock import AsyncMock
from urllib.parse import urlparse

import pytest
from androidtvremote2.remotemessage_pb2 import RemoteKeyCode

from adapters.android import KEYS
from adapters.base import Unsupported
from adapters.philips import Philips
from adapters.samsung import Samsung
from adapters.sony import Sony
from adapters.webos import WebOS
from discovery.scan import parse
from tests.e2e import TestNetwork as Local


def test_ssdp_hint_untrusted_location():
    packet = (
        b"HTTP/1.1 200 OK\r\nST: roku:ecp\r\nLocation: https://untrusted.invalid/\r\n"
    )
    assert parse(Local(), "127.0.0.1", packet)["ip"] == "127.0.0.1"


def test_android_keys():
    for k in KEYS.values():
        assert RemoteKeyCode.Value("KEYCODE_" + k) > 0


@pytest.mark.asyncio
async def test_sony(monkeypatch):
    d = dict(ip="127.0.0.1", protocol="sony", private={"token": "test-only"})
    sony = Sony(d)
    calls = []

    async def post(service, **kwargs):
        calls.append((service, kwargs))
        if service == "IRCC":
            return
        result = {
            "getPowerStatus": [{"status": "active"}],
            "getSystemInformation": [{"model": "Sim"}],
            "getRemoteControllerInfo": [{}, [dict(name="Home", value="TEST")]],
            "getApplicationList": [[dict(uri="player", title="Sim")]],
            "getVolumeInformation": [[dict(target="speaker")]],
            "getCurrentExternalInputsStatus": [[dict(uri="extInput:hdmi?port=2")]],
        }
        return json.dumps({"result": result.get(kwargs["json"]["method"], [])})

    monkeypatch.setattr(sony, "post", post)
    await sony.probe()
    assert "home" in d["keys"] and "mute" not in d["keys"]
    await sony.send("home", "")
    assert "<IRCCCode>TEST</IRCCCode>" in calls[-1][1]["content"]
    await sony.send("volume", "20")
    assert calls[-1][1]["json"]["params"] == [dict(target="speaker", volume="20")]


@pytest.mark.asyncio
async def test_webos_pointer(monkeypatch):
    lg = WebOS(dict(ip="127.0.0.1"))
    lg.call = AsyncMock(
        return_value=dict(socketPath="wss://untrusted.invalid:3001/path")
    )
    lg.open = AsyncMock()
    with pytest.raises(Unsupported):
        await lg.pointer()
    lg.open.assert_not_called()


@pytest.mark.asyncio
async def test_samsung(monkeypatch):
    tv = Samsung(dict(ip="127.0.0.1"))
    tv.open = AsyncMock()
    tv.event = AsyncMock(return_value={"data": {"token": "unit-test"}})
    await tv.register()
    assert urlparse(tv.open.call_args.args[0]).port == 8002
    tv.ensure = AsyncMock()
    tv.write = AsyncMock()
    await tv.send("louder", "")
    assert tv.write.call_args.kwargs["params"]["DataOfCmd"] == "KEY_VOLUP"


@pytest.mark.asyncio
async def test_philips():
    tv = Philips(dict(ip="127.0.0.1"))
    tv.request = AsyncMock(
        side_effect=['{"name":"Sim"}', '{"min":0,"max":60,"current":10}', ""]
    )
    await tv.probe()
    await tv.send("volume", "20")
    tv.request.assert_called_with("/1/audio/volume", "POST", json={"current": 12})


def test_packages_reject_urls():
    from pydantic import ValidationError

    from backend.models import Packages

    with pytest.raises(ValidationError):
        Packages(apps={"https://example.invalid": "App"})
    assert Packages(apps={"org.example.app": "Example"}).apps


@pytest.mark.asyncio
async def test_ip_change(tmp_path, monkeypatch):
    from adapters.roku import Roku
    from backend.hub import Hub
    from backend.models import Pair
    from backend.store import Store

    class Replacement(Local):
        def target(self, ip):
            if not ip.startswith("127."):
                raise ValueError
            return ip

    async def probe(self, full=True):
        self.describe("Test", ["home"])

    monkeypatch.setattr(Roku, "probe", probe)
    db = Store(tmp_path)
    hub = Hub(db, Replacement(), lambda: None)
    pair = Pair(name="Room", ip="127.0.0.1", protocol="roku", consent=True)
    old = await hub.pair(pair, "qa")
    replacement = Pair(
        name="Room", ip="127.0.0.2", protocol="roku", consent=True, replace=old["id"]
    )
    new = await hub.pair(replacement, "qa")
    assert old["id"] == new["id"] and db.all("tv")[0]["ip"] == "127.0.0.2"
    await hub.close()
    db.db.close()
