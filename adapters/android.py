from androidtvremote2 import AndroidTVRemote
from androidtvremote2.exceptions import InvalidAuth

from .base import Adapter, Denied

KEYS = dict(
    up="DPAD_UP",
    down="DPAD_DOWN",
    left="DPAD_LEFT",
    right="DPAD_RIGHT",
    ok="DPAD_CENTER",
    back="BACK",
    home="HOME",
    settings="SETTINGS",
    source="TV_INPUT",
    play="MEDIA_PLAY",
    pause="MEDIA_PAUSE",
    rewind="MEDIA_REWIND",
    forward="MEDIA_FAST_FORWARD",
    louder="VOLUME_UP",
    quieter="VOLUME_DOWN",
    mute="VOLUME_MUTE",
    channelup="CHANNEL_UP",
    channeldown="CHANNEL_DOWN",
    on="WAKEUP",
    off="SLEEP",
    erase="DEL",
)
KEYS.update({f"hdmi{i}": f"TV_INPUT_HDMI_{i}" for i in range(1, 5)})


class Android(Adapter):
    """Remote Service v2 shared by Android TV, Google TV and compatible OEMs."""

    def __init__(self, d, path):
        super().__init__(d)
        self.client = AndroidTVRemote(
            "Universal Smart Remote",
            str(path / "android-cert.pem"),
            str(path / "android-key.pem"),
            self.ip,
        )
        self.connected = False
        self.client.add_is_available_updated_callback(self.availability)

    def availability(self, available):
        self.connected = available

    async def start(self):
        await self.client.async_generate_cert_if_missing()
        await self.client.async_start_pairing()

    async def finish(self, code):
        try:
            await self.client.async_finish_pairing(code)
        except (InvalidAuth, ValueError) as e:
            raise Denied from e

    async def close(self):
        self.client.disconnect()
        self.connected = False

    async def ensure(self):
        if not self.connected:
            try:
                await self.client.async_connect()
            except InvalidAuth as e:
                raise Denied from e
            self.connected = True

    async def probe(self, full=True):
        await self.ensure()
        info = self.client.device_info or {}
        state = {True: "Encendida", False: "En reposo", None: ""}[self.client.is_on]
        self.describe(
            info.get("model"),
            [*KEYS, "digit", "text"],
            apps=self.d.get("apps"),
            state=state + " " + (self.client.current_app or ""),
            maker=info.get("manufacturer", "Android TV"),
        )

    async def send(self, key, value):
        await self.ensure()
        if key == "app":
            return self.client.send_launch_app_command(value)
        if key == "text":
            self.client.send_text(value)
        else:
            self.client.send_key_command(value if key == "digit" else KEYS[key])
