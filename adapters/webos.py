import re
import uuid
from urllib.parse import urlsplit

from aiowebostv import endpoints as ep
from aiowebostv.handshake import REGISTRATION_PAYLOAD

from .base import Denied, Unsupported
from .socket import SocketAdapter

BUTTONS = dict(
    up="UP",
    down="DOWN",
    left="LEFT",
    right="RIGHT",
    ok="ENTER",
    home="HOME",
    back="BACK",
    mute="MUTE",
    settings="MENU",
    source="INPUT_HUB",
    info="INFO",
)
CALLS = dict(
    louder=ep.VOLUME_UP,
    quieter=ep.VOLUME_DOWN,
    channelup=ep.TV_CHANNEL_UP,
    channeldown=ep.TV_CHANNEL_DOWN,
    off=ep.POWER_OFF,
    play=ep.MEDIA_PLAY,
    pause=ep.MEDIA_PAUSE,
    forward=ep.MEDIA_FAST_FORWARD,
    rewind=ep.MEDIA_REWIND,
    volume=ep.SET_VOLUME,
    text=ep.INSERT_TEXT,
    app=ep.LAUNCH_APP,
)


class WebOS(SocketAdapter):
    async def register(self):
        self.ws = await self.open(f"wss://{self.ip}:3001")
        payload = REGISTRATION_PAYLOAD.copy()
        if token := self.secret.get("token"):
            payload["client-key"] = token
        await self.write(type="register", id="register_0", payload=payload)
        while True:
            msg = await self.read()
            if msg["type"] == "error":
                raise Denied
            if msg["type"] == "registered":
                self.secret["token"] = msg["payload"].get(
                    "client-key"
                ) or self.secret.get("token")
                if not self.secret["token"]:
                    raise Denied
                return

    async def call(self, path, **data):
        rid = uuid.uuid4().hex
        await self.write(type="request", id=rid, uri="ssap://" + path, payload=data)
        while True:
            res = await self.read()
            if res.get("id") == rid:
                if res["type"] == "error" or not res["payload"].get(
                    "returnValue", True
                ):
                    raise Unsupported
                return res["payload"]

    async def pointer(self):
        uri = urlsplit((await self.call(ep.INPUT_SOCKET))["socketPath"])
        if (
            uri.scheme != "wss"
            or uri.hostname != self.ip
            or uri.port != 3001
            or uri.username
            or not re.fullmatch(r"/[a-zA-Z0-9/._-]+", uri.path)
        ):
            raise Unsupported
        return await self.open(f"wss://{self.ip}:3001" + uri.path)

    async def probe(self, full=True):
        await self.ensure()
        try:
            self.d["state"] = (await self.call(ep.GET_POWER_STATE)).get("state", "")
        except Unsupported:
            self.d["state"] = ""
        if not full:
            return
        keys = [k for k in CALLS if k != "app"]
        apps = {}
        model = "webOS"
        try:
            model = (await self.call(ep.GET_SYSTEM_INFO)).get("modelName")
        except Unsupported:
            pass
        try:
            sock = await self.pointer()
            await sock.close()
            keys.extend([*BUTTONS, "digit"])
        except Unsupported:
            pass
        try:
            apps = {
                a["id"]: a["title"]
                for a in (await self.call(ep.GET_APPS)).get("launchPoints", [])
                if a.get("title") and a.get("id")
            }
        except Unsupported:
            pass
        try:
            for dev in (await self.call(ep.GET_INPUTS)).get("devices", []):
                if re.fullmatch("HDMI[1-4]", dev["id"]):
                    keys.append(dev["id"].lower())
        except Unsupported:
            pass
        self.describe(model, keys, apps, self.d["state"], "LG")

    async def send(self, key, value):
        await self.ensure()
        if key in BUTTONS or key == "digit":
            sock = await self.pointer()
            try:
                await sock.send(
                    f"type:button\nname:{value if key == 'digit' else BUTTONS[key]}\n\n"
                )
            finally:
                await sock.close()
        elif key.startswith("hdmi"):
            await self.call(ep.SET_INPUT, inputId=key.upper())
        else:
            params = {}
            if key == "volume":
                params = {"volume": int(value)}
            if key == "app":
                params = {"id": value}
            if key == "text":
                params = {"text": value, "replace": False}
            await self.call(CALLS[key], **params)
