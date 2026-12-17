"""Simulate a TV with independent generated protobuf definitions and real TLS."""

import asyncio
import hashlib
import ssl
from contextlib import asynccontextmanager

import pytest
from androidtvremote2 import polo_pb2 as polo
from androidtvremote2 import remotemessage_pb2 as remote
from androidtvremote2.certificate_generator import generate_selfsigned_cert
from androidtvremote2.pairing import _get_modulus_and_exponent, _int_to_bytes
from cryptography import x509
from google.protobuf.internal.encoder import _VarintBytes

from mobile import remote_v2 as v2


async def get(reader, cls):
    size = 0
    for bit in (0, 7, 14):
        n = (await reader.readexactly(1))[0]
        size |= (n & 127) << bit
        if n < 128:
            break
    return cls.FromString(await reader.readexactly(size))


async def put(writer, msg):
    data = msg.SerializeToString()
    frame = _VarintBytes(len(data)) + data
    writer.write(frame[:1])
    await writer.drain()
    await asyncio.sleep(0)
    writer.write(frame[1:])
    await writer.drain()


class GoogleTV:
    def __init__(self, tmp, client):
        self.commands = asyncio.Queue()
        self.ping = asyncio.Event()
        self.tasks = set()
        self.errors = []
        cert, key = generate_selfsigned_cert("Sim")
        file = tmp / "sim.pem"
        file.write_bytes(cert + key)
        self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.context.load_cert_chain(str(file))
        self.context.load_verify_locations(
            cadata=client.split(b"-----END CERTIFICATE-----")[0].decode()
            + "-----END CERTIFICATE-----\n"
        )
        self.context.verify_mode = ssl.CERT_REQUIRED
        self.cert = x509.load_pem_x509_certificate(cert)

    async def pair(self, r, w):
        def parts(cert):
            return b"".join(map(_int_to_bytes, _get_modulus_and_exponent(cert)))

        peer = x509.load_der_x509_certificate(
            w.get_extra_info("ssl_object").getpeercert(binary_form=True)
        )
        suffix = b"\x0f\xbe"
        proof = hashlib.sha256(parts(peer) + parts(self.cert) + suffix).digest()
        self.code = (proof[:1] + suffix).hex()
        for request, reply in [
            ("pairing_request", "pairing_request_ack"),
            ("options", "options"),
            ("configuration", "configuration_ack"),
            ("secret", "secret_ack"),
        ]:
            msg = await get(r, polo.OuterMessage)
            assert msg.IsInitialized() and msg.HasField(request)
            assert msg.protocol_version == 2 and msg.status == 200
            ack = polo.OuterMessage(protocol_version=2, status=200)
            getattr(ack, reply).SetInParent()
            if request == "pairing_request":
                assert msg.pairing_request.service_name == "atvremote"
            if request == "options":
                assert msg.options.input_encodings[0].symbol_length == 6
                ack.options.output_encodings.add(type=3, symbol_length=6)
            if request == "configuration":
                assert msg.configuration.encoding.type == 3
            if request == "secret":
                assert msg.secret.secret == proof
                ack.secret_ack.secret = proof
            await put(w, ack)

    async def control(self, r, w):
        msg = remote.RemoteMessage
        await put(w, msg(remote_configure=remote.RemoteConfigure(code1=1023)))
        assert (await get(r, msg)).remote_configure.code1 == 611
        await put(w, msg(remote_set_active=remote.RemoteSetActive(active=611)))
        assert (await get(r, msg)).remote_set_active.active == 611
        await put(w, msg(remote_start=remote.RemoteStart(started=True)))
        await put(w, msg(remote_ping_request=remote.RemotePingRequest(val1=321)))
        while True:
            data = await get(r, msg)
            if data.HasField("remote_ping_response"):
                assert data.remote_ping_response.val1 == 321
                self.ping.set()
            else:
                self.commands.put_nowait(data)

    def serve(self, handler):
        async def run(r, w):
            self.tasks.add(asyncio.current_task())
            try:
                await handler(r, w)
            except (asyncio.IncompleteReadError, ConnectionError):
                pass
            except Exception as exc:
                self.errors.append(exc)
            finally:
                w.close()
                self.tasks.discard(asyncio.current_task())

        return run


@asynccontextmanager
async def tv_server(tmp, monkeypatch):
    creds = v2.Credentials(tmp / "phone")
    tv = GoogleTV(tmp, creds.identity())
    original = asyncio.open_connection
    servers = {}
    for port, handler in [(6467, tv.pair), (6466, tv.control)]:
        servers[port] = await asyncio.start_server(
            tv.serve(handler), "127.0.0.1", 0, ssl=tv.context
        )

    async def route(ip, port, **kw):
        assert ip == "127.0.0.1"
        return await original(ip, servers[port].sockets[0].getsockname()[1], **kw)

    monkeypatch.setattr(v2, "local_address", lambda ip: "127.0.0.1")
    monkeypatch.setattr(asyncio, "open_connection", route)
    try:
        async with asyncio.timeout(10):
            yield tv, creds
    finally:
        for s in servers.values():
            s.close()
        for task in list(tv.tasks):
            task.cancel()
        await asyncio.gather(*tv.tasks, return_exceptions=True)
        for s in servers.values():
            await s.wait_closed()
        assert tv.errors == []


@pytest.mark.asyncio
async def test_phone_pair_control_reopen(tmp_path, monkeypatch):
    async with tv_server(tmp_path, monkeypatch) as (tv, creds):
        phone = v2.PhoneRemote(creds, lambda _: None)
        await phone.request_code("TV")
        assert phone.pending and not phone.ready
        await phone.confirm(tv.code.upper())
        assert phone.ready
        await tv.ping.wait()
        await phone.send("louder")
        key = (await tv.commands.get()).remote_key_inject
        assert (
            key.key_code == remote.KEYCODE_VOLUME_UP and key.direction == remote.SHORT
        )
        phone.close()
        again = v2.PhoneRemote(creds, lambda _: None)
        await again.connect("TV")
        await again.send("app", "org.example.player")
        launch = (await tv.commands.get()).remote_app_link_launch_request
        assert launch.app_link == "market://launch?id=org.example.player"
        again.close()
        creds.forget()
        assert not creds.pin.exists() and not creds.key.exists()


@pytest.mark.asyncio
async def test_phone_wrong_code_and_changed_identity(tmp_path, monkeypatch):
    async with tv_server(tmp_path, monkeypatch) as (tv, creds):
        phone = v2.PhoneRemote(creds, lambda _: None)
        await phone.request_code("TV")
        invalid = ("0" if tv.code[0] != "0" else "1") + tv.code[1:]
        with pytest.raises(v2.RemoteError, match="incorrecto"):
            await phone.confirm(invalid)
        phone.close()
        assert not creds.pin.exists()
        creds.save(creds.pin, b"mismatch")
        with pytest.raises(v2.RemoteError, match="certificado"):
            await phone.connect("TV")
        assert not phone.ready and tv.commands.empty()


@pytest.mark.parametrize(
    "bad",
    [
        "localhost",
        "127.0.0.1",
        "https://example.org",
        "169.254.169.254",
        "203.0.113.1",
        "::1",
    ],
)
def test_phone_reject_non_lan(bad):
    with pytest.raises(v2.RemoteError):
        v2.local_address(bad)


def test_phone_keymap():
    from adapters.android import KEYS

    for key, code in v2.KEY_CODES.items():
        name = key if key.isdigit() else KEYS[key]
        assert code == remote.RemoteKeyCode.Value("KEYCODE_" + name)
    with pytest.raises(ValueError):
        v2.fields(b"\x0a\x7f")


@pytest.mark.asyncio
async def test_carnets_file_buttons(tmp_path, monkeypatch):
    import json
    from pathlib import Path

    import nbformat

    from mobile.build_notebook import OUT, build

    data = json.loads(OUT.read_text())
    assert data == build()
    nbformat.validate(data)
    assert not data["cells"][1]["outputs"]
    src = "".join(data["cells"][1]["source"])
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    ns = {}
    exec(compile(src, "Mando-TCL.ipynb", "exec"), ns)
    panel = ns["_smart_remote"]
    async with tv_server(tmp_path, monkeypatch) as (tv, creds):
        ns["local_address"] = lambda ip: "127.0.0.1"
        panel.creds = panel.remote.credentials = creds
        panel.address_file = creds.folder / "address"
        panel.ip.value = "TV"
        panel.pair_button.click()
        await panel.task
        assert panel.remote.pending
        panel.code.value = tv.code
        panel.confirm_button.click()
        await panel.task
        assert panel.remote.ready and not panel.code.value, panel.info.value
        assert panel.remote_view.layout.display != "none"
        panel.buttons["home"].click()
        await panel.task
        assert (
            await tv.commands.get()
        ).remote_key_inject.key_code == remote.KEYCODE_HOME
        panel.done.click()
        await panel.task
        panel.erase_confirm.value = True
        panel.erase.click()
        await panel.task
        assert not creds.pin.exists() and not creds.key.exists()
        panel.close()
