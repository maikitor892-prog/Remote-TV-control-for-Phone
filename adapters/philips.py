import json

from .base import HTTP, Unsupported

KEYS = dict(
    up="CursorUp",
    down="CursorDown",
    left="CursorLeft",
    right="CursorRight",
    ok="Confirm",
    back="Back",
    home="Home",
    play="Play",
    pause="Pause",
    rewind="Rewind",
    forward="FastForward",
    louder="VolumeUp",
    quieter="VolumeDown",
    mute="Mute",
    channelup="ChannelStepUp",
    channeldown="ChannelStepDown",
    off="Standby",
)


class Philips(HTTP):
    """JointSPACE v1 only."""

    port = 1925

    async def probe(self, full=True):
        info = json.loads(await self.request("/1/system"))
        if (
            not ("name" in info or "model" in info)
            or info.get("api_version", {}).get("Major", 1) != 1
        ):
            raise Unsupported
        vol = json.loads(await self.request("/1/audio/volume"))
        self.secret["range"] = [vol["min"], vol["max"]]
        self.describe(
            info.get("model") or info.get("name"),
            [*KEYS, "digit", "volume"],
            state=f"Vol. {vol['current']}",
            maker="Philips",
        )

    async def send(self, key, value):
        if key == "volume":
            lo, hi = self.secret["range"]
            return await self.request(
                "/1/audio/volume",
                "POST",
                json={"current": round(lo + (hi - lo) * int(value) / 100)},
            )
        await self.request(
            "/1/input/key",
            "POST",
            json={"key": "Digit" + value if key == "digit" else KEYS[key]},
        )
