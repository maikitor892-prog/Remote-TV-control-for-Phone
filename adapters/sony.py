import json
import re

from .base import HTTP, Denied, Unsupported

NAMES = dict(
    up="Up",
    down="Down",
    left="Left",
    right="Right",
    ok="Confirm",
    back="Return",
    home="Home",
    info="Display",
    play="Play",
    pause="Pause",
    rewind="Rewind",
    forward="Forward",
    louder="VolumeUp",
    quieter="VolumeDown",
    mute="Mute",
    channelup="ChannelUp",
    channeldown="ChannelDown",
    settings="Options",
    source="Input",
)


class Sony(HTTP):
    async def post(self, service, **kw):
        headers = {"X-Auth-PSK": self.secret["token"], **kw.pop("headers", {})}
        return await self.request("/sony/" + service, "POST", headers=headers, **kw)

    async def rpc(self, service, method, **params):
        payload = dict(
            method=method, id=1, version="1.0", params=[params] if params else []
        )
        res = json.loads(await self.post(service, json=payload))
        if "error" in res:
            if res["error"][0] in (403, 401):
                raise Denied
            raise Unsupported
        return res["result"]

    async def probe(self, full=True):
        if not self.secret.get("token"):
            raise Denied
        power = (await self.rpc("system", "getPowerStatus"))[0]["status"]
        if not full:
            self.d.update(state=power)
            return
        model = (await self.rpc("system", "getSystemInformation"))[0].get(
            "model", "BRAVIA"
        )
        keys = ["on", "off"]
        apps = {}
        try:
            codes = {
                c["name"]: c["value"]
                for c in (await self.rpc("system", "getRemoteControllerInfo"))[1]
                if re.fullmatch(r"[a-zA-Z0-9+/=]{4,128}", c["value"])
            }
            self.secret["codes"] = codes
            keys.extend(k for k, v in NAMES.items() if v in codes)
            if all(f"Num{n}" in codes for n in range(10)):
                keys.append("digit")
        except Unsupported:
            pass
        try:
            apps = {
                a["uri"]: a["title"]
                for a in (await self.rpc("appControl", "getApplicationList"))[0]
            }
        except Unsupported:
            pass
        try:
            sources = (await self.rpc("avContent", "getCurrentExternalInputsStatus"))[0]
            self.secret["inputs"] = {
                "hdmi" + s["uri"][-1]: s["uri"]
                for s in sources
                if re.fullmatch(r"extInput:hdmi\?port=[1-4]", s["uri"])
            }
            keys.extend(self.secret["inputs"])
        except Unsupported:
            pass
        try:
            if any(
                x.get("target") == "speaker"
                for x in (await self.rpc("audio", "getVolumeInformation"))[0]
            ):
                keys.append("volume")
        except Unsupported:
            pass
        self.describe(model, keys, apps, power, "Sony")

    async def send(self, key, value):
        if key in ("on", "off"):
            return await self.rpc("system", "setPowerStatus", status=key == "on")
        if key == "volume":
            return await self.rpc(
                "audio", "setAudioVolume", target="speaker", volume=value
            )
        if key == "app":
            return await self.rpc("appControl", "setActiveApp", uri=value)
        if key.startswith("hdmi"):
            return await self.rpc(
                "avContent", "setPlayContent", uri=self.secret["inputs"][key]
            )
        code = self.secret["codes"]["Num" + value if key == "digit" else NAMES[key]]
        urn = "urn:schemas-sony-com:service:IRCC:1"
        body = f'<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" s:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body><u:X_SendIRCC xmlns:u="{urn}"><IRCCCode>{code}</IRCCCode></u:X_SendIRCC></s:Body></s:Envelope>'
        await self.post(
            "IRCC",
            content=body,
            headers={
                "Content-Type": "text/xml; charset=UTF-8",
                "SOAPACTION": f'"{urn}#X_SendIRCC"',
            },
        )
