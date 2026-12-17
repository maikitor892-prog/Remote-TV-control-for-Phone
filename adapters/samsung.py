import asyncio
import base64
from urllib.parse import urlencode

from .base import Denied
from .socket import SocketAdapter

KEYS = dict(
    up="UP",
    down="DOWN",
    left="LEFT",
    right="RIGHT",
    ok="ENTER",
    back="RETURN",
    home="HOME",
    settings="MENU",
    info="INFO",
    source="SOURCE",
    play="PLAY",
    pause="PAUSE",
    rewind="REWIND",
    forward="FF",
    louder="VOLUP",
    quieter="VOLDOWN",
    mute="MUTE",
    channelup="CHUP",
    channeldown="CHDOWN",
    power="POWER",
)


def encode(s):
    return base64.b64encode(s.encode()).decode()


class Samsung(SocketAdapter):
    async def register(self):
        query = {"name": encode("Universal Smart Remote")}
        if token := self.secret.get("token"):
            query["token"] = token
        self.ws = await self.open(
            f"wss://{self.ip}:8002/api/v2/channels/samsung.remote.control?"
            + urlencode(query)
        )
        msg = await self.event("ms.channel.connect")
        if token := msg["data"].get("token"):
            self.secret["token"] = token

    async def event(self, name):
        while True:
            msg = await self.read()
            if msg.get("event") in (
                "ms.channel.unauthorized",
                "ms.channel.timeOut",
                "ms.error",
            ):
                raise Denied
            if msg.get("event") == name:
                return msg

    async def probe(self, full=True):
        await self.ensure()
        await (await self.ws.ping())
        if not full:
            return
        apps = {}
        await self.write(
            method="ms.channel.emit",
            params={"to": "host", "event": "ed.installedApp.get"},
        )
        try:
            async with asyncio.timeout(2):
                res = await self.event("ed.installedApp.get")
                items = res["data"]["data"]
                apps = {str(a["appId"]): a["name"] for a in items}
                self.secret["types"] = {
                    str(a["appId"]): a.get("app_type") for a in items
                }
        except (TimeoutError, KeyError, TypeError, Denied):
            pass
        self.describe("Tizen", [*KEYS, "digit", "text"], apps, maker="Samsung")

    async def send(self, key, value):
        await self.ensure()
        if key == "app":
            mode = (
                "DEEP_LINK"
                if str(self.secret["types"][value]) == "2"
                else "NATIVE_LAUNCH"
            )
            return await self.write(
                method="ms.channel.emit",
                params={
                    "to": "host",
                    "event": "ed.apps.launch",
                    "data": {"appId": value, "action_type": mode, "metaTag": ""},
                },
            )
        if key == "text":
            await self.write(
                method="ms.channel.emit",
                params={"to": "broadcast", "event": "custom.remote.textReceived"},
            )
            params = dict(
                Cmd=encode(value), DataOfCmd="base64", TypeOfRemote="SendInputString"
            )
        else:
            params = dict(
                Cmd="Click",
                DataOfCmd="KEY_" + (value if key == "digit" else KEYS[key]),
                Option="false",
                TypeOfRemote="SendRemoteKey",
            )
        await self.write(method="ms.remote.control", params=params)
