import asyncio
import time
import uuid

import pytest
from fastapi import HTTPException

from adapters.base import Adapter
from ai.local import interpret
from automation.scheduler import Scheduler
from backend.hub import Hub
from backend.models import Routine, Step
from backend.store import Store
from tests.e2e import TestNetwork as Local


class Simulator(Adapter):
    failed = False
    calls = []

    async def probe(self, full=True):
        if self.failed:
            raise ConnectionError()

    async def send(self, k, v):
        self.calls.append((self.d["id"], k))
        await asyncio.sleep(0.01)


@pytest.fixture
def home(tmp_path):
    store = Store(tmp_path)
    hub = Hub(store, Local(), lambda: None)
    Simulator.calls = []
    for i, brand in enumerate(("sony", "webos")):
        d = dict(
            id=uuid.uuid4().hex,
            protocol=brand,
            ip="127.0.0.1",
            online=True,
            error="",
            keys=["volume", "louder", "off", "app", "hdmi2"],
            apps={"a": "YouTube"},
        )
        hub.save(d)
        hub.clients[d["id"]] = Simulator(d)
    yield hub
    store.db.close()


@pytest.mark.parametrize(
    "text,key,value,minutes",
    [
        ("Sube el volumen.", "louder", "", 0),
        ("Pon el volumen al 20%", "volume", "20", 0),
        ("Obre YouTube", "app", "a", 0),
        ("Open YouTube", "app", "a", 0),
        ("Apaga la televisión dentro de 30 minutos.", "off", "", 30),
        ("Cambia a HDMI 2", "hdmi2", "", 0),
        ("Turn off all TVs", "off", "", 0),
        ("Puja el volum", "louder", "", 0),
        ("Apaga totes les televisions", "off", "", 0),
    ],
)
def test_rules(home, text, key, value, minutes):
    res = interpret(home, next(iter(home.tvs)), text)
    assert (res["step"]["key"], res["step"]["value"], res["minutes"]) == (
        key,
        value,
        minutes,
    )


@pytest.mark.asyncio
async def test_schedule(home):
    scheduler = Scheduler(home)
    for i, uid in enumerate(home.tvs):
        r = scheduler.add(
            Routine(
                name=["Modo cine", "Noche"][i],
                steps=[Step(device=uid, key="off")],
                minutes=10,
            )
        )
        scheduler.update(r, next=time.time() - 1)
    assert interpret(home, uid, "Pon el modo cine")["routine"]
    scheduler = Scheduler(home)
    scheduler.tick()
    assert len(scheduler.jobs) == 2
    scheduler.tick()
    await asyncio.gather(*scheduler.jobs.values())
    assert len(Simulator.calls) == 2
    assert all(r["next"] == 0 and not r["running"] for r in home.store.all("rules"))


@pytest.mark.asyncio
async def test_wifi_reconnect(home, monkeypatch):
    uid = next(iter(home.tvs))
    home.clients[uid].failed = True
    with pytest.raises(HTTPException):
        await home.operation(uid)
    assert not home.tv(uid)["online"]
    monkeypatch.setattr(home, "client", Simulator)
    assert (await home.operation(uid))["online"]
    assert (await home.operation("all", Step(device="all", key="off")))["sent"] == 2
