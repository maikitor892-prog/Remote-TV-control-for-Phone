import pytest

from adapters.base import Denied
from adapters.roku import Roku


@pytest.mark.asyncio
async def test_roku(monkeypatch):
    calls = []
    tv = Roku({"protocol": "roku", "ip": "127.0.0.1"})
    serial = "A"

    async def reply(path, method="GET"):
        if path == "/query/device-info":
            return f"<device-info><is-tv>true</is-tv><serial-number>{serial}</serial-number></device-info>"
        if path == "/query/apps":
            return '<apps><app id="8">YouTube</app><app id="tvinput.hdmi2">HDMI</app></apps>'
        calls.append((path, method))

    monkeypatch.setattr(tv, "request", reply)
    await tv.probe()
    assert "hdmi2" in tv.d["keys"] and "hdmi1" not in tv.d["keys"]
    for k, v in [("louder", ""), ("app", "8"), ("text", "ñ/"), ("hdmi2", "")]:
        await tv.send(k, v)
    assert calls == [
        (s, "POST")
        for s in [
            "/keypress/VolumeUp",
            "/launch/8",
            "/keypress/Lit_%C3%B1",
            "/keypress/Lit_%2F",
            "/keypress/InputHDMI2",
        ]
    ]
    serial = "B"
    with pytest.raises(Denied):
        await tv.send("off", "")
