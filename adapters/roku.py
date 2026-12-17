import re
from urllib.parse import quote

from defusedxml.ElementTree import fromstring

from .base import HTTP, Denied, Unsupported

NAV = dict(
    up="Up",
    down="Down",
    left="Left",
    right="Right",
    ok="Select",
    back="Back",
    home="Home",
    info="Info",
    toggleplay="Play",
    rewind="Rev",
    forward="Fwd",
    erase="Backspace",
    replay="InstantReplay",
)
TV = dict(
    louder="VolumeUp",
    quieter="VolumeDown",
    mute="VolumeMute",
    channelup="ChannelUp",
    channeldown="ChannelDown",
    on="PowerOn",
    off="PowerOff",
)


class Roku(HTTP):
    port = 8060

    async def info(self):
        node = fromstring(await self.request("/query/device-info"))
        if node.tag != "device-info":
            raise Unsupported
        serial = node.findtext("serial-number")
        if self.secret.get("serial") and serial != self.secret["serial"]:
            raise Denied
        self.secret["serial"] = serial
        return node

    async def probe(self, full=True):
        node = await self.info()
        tv = node.findtext("is-tv") == "true"
        keys = [*NAV, "text", "digit"]
        if tv:
            keys.extend(TV)
        apps = {}
        if full:
            try:
                for app in fromstring(await self.request("/query/apps")).findall("app"):
                    code = app.get("id", "")
                    if re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", code) and app.text:
                        apps[code] = app.text[:128]
                    if tv and re.fullmatch(r"tvinput\.hdmi[1-4]", code):
                        keys.append(code.split(".")[1])
            except (Unsupported, Denied):
                pass
        else:
            apps = self.d["apps"]
            keys.extend(k for k in self.d["keys"] if k.startswith("hdmi"))
        self.describe(
            node.findtext("model-name"),
            keys,
            apps,
            node.findtext("power-mode"),
            node.findtext("vendor-name") or "Roku",
        )
        self.d["reported"] = node.findtext("user-device-name") or node.findtext(
            "friendly-device-name"
        )

    async def send(self, key, value):
        if self.secret.get("serial"):
            await self.info()
        if key == "app":
            return await self.request("/launch/" + value, "POST")
        if key in ("digit", "text"):
            for c in value:
                await self.request("/keypress/Lit_" + quote(c, safe=""), "POST")
            return
        command = "Input" + key.upper() if key.startswith("hdmi") else (NAV | TV)[key]
        await self.request("/keypress/" + command, "POST")
