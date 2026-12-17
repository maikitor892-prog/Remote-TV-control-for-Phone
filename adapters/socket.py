import hashlib
import json
import ssl

from websockets.asyncio.client import ClientConnection, connect
from websockets.protocol import State

from .base import Adapter, Denied


class Direct(connect):
    def process_redirect(self, exc):
        return exc


class SocketAdapter(Adapter):
    ws = None

    async def open(self, uri):
        vault = self.secret

        class Pinned(ClientConnection):
            async def handshake(self, *args, **kwargs):
                tls = self.transport.get_extra_info("ssl_object")
                fingerprint = hashlib.sha256(
                    tls.getpeercert(binary_form=True)
                ).hexdigest()
                if vault.setdefault("fingerprint", fingerprint) != fingerprint:
                    raise Denied
                await super().handshake(*args, **kwargs)

        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        return await Direct(
            uri,
            ssl=context,
            proxy=None,
            create_connection=Pinned,
            open_timeout=5,
            close_timeout=1,
            max_size=1048576,
        )

    async def ensure(self):
        if not self.ws or self.ws.state != State.OPEN:
            await self.register()

    async def write(self, **msg):
        await self.ws.send(json.dumps(msg))

    async def read(self):
        return json.loads(await self.ws.recv())

    async def close(self):
        if self.ws:
            await self.ws.close()
        self.ws = None
