"""Small Android TV Remote v2 client for Carnets. No server, pip or external URLs."""

import asyncio
import hashlib
import hmac
import os
import re
import socket
import ssl
import tempfile
from datetime import datetime, timedelta, timezone
from ipaddress import IPv4Address, IPv4Network
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID


class RemoteError(Exception):
    """Only these messages are safe to display in the notebook."""


def local_address(value):
    try:
        addr = IPv4Address(value.strip())
    except ValueError:
        raise RemoteError("Escribe la dirección IPv4 de la TV, sin puerto.") from None
    private = ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
    if not any(addr in IPv4Network(block) for block in private):
        raise RemoteError("Usa solo la IP privada de tu TV en la red de casa.")
    segment = IPv4Network((addr, 24), strict=False)
    if addr in (segment.network_address, segment.broadcast_address):
        raise RemoteError("Comprueba la dirección de la TV.")
    # UDP connect chooses a local route without transmitting a datagram.
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as route:
        route.connect((str(addr), 6467))
        source = IPv4Address(route.getsockname()[0])
    if source == addr or source not in segment:
        raise RemoteError("Usa la misma Wi-Fi y el mismo segmento /24. Revisa la VPN.")
    return str(addr)


# Length-delimited protobuf messages, restricted to the wire types used here.
# Field numbers from polo.proto and remotemessage.proto (androidtvremote2).
def varint(number):
    if not 0 <= number < 2**64:
        raise ValueError("varint")
    out = bytearray()
    while number >= 128:
        out.append(128 | (number & 127))
        number >>= 7
    out.append(number)
    return bytes(out)


def field(tag, value):
    if isinstance(value, int):
        return varint(tag << 3) + varint(value)
    return varint((tag << 3) | 2) + varint(len(value)) + value


def fields(raw):
    pos = 0

    def integer():
        nonlocal pos
        start = pos
        for shift in range(0, 70, 7):
            if pos >= len(raw):
                break
            byte = raw[pos]
            pos += 1
            if byte < 128:
                n = sum((b & 127) << (7 * i) for i, b in enumerate(raw[start:pos]))
                if n < 2**64:
                    return n
                break
        raise ValueError("varint")

    result = {}
    while pos < len(raw):
        tag, kind = divmod(integer(), 8)
        if not tag or kind not in (0, 1, 2, 5):
            raise ValueError("wire type")
        if kind == 0:
            result[tag] = integer()
        else:
            size = integer() if kind == 2 else (8 if kind == 1 else 4)
            if pos + size > len(raw):
                raise ValueError("length")
            result[tag] = raw[pos : pos + size]
            pos += size
    return result


async def receive(reader):
    size = 0
    for shift in (0, 7, 14):
        b = (await reader.readexactly(1))[0]
        size |= (b & 127) << shift
        if b < 128:
            if not 0 < size <= 65536:
                break
            return fields(await reader.readexactly(size))
    raise ValueError("frame length")


async def write_frame(writer, data):
    writer.write(varint(len(data)) + data)
    await writer.drain()


def new_identity():
    backend = default_backend()
    key = rsa.generate_private_key(
        public_exponent=65537, key_size=2048, backend=backend
    )
    owner = x509.Name(
        [x509.NameAttribute(NameOID.COMMON_NAME, "Universal Smart Remote")]
    )
    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(owner)
        .issuer_name(owner)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=730))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .sign(key, hashes.SHA256(), backend)
    )
    return cert.public_bytes(serialization.Encoding.PEM) + key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )


def public_parts(cert):
    public = cert.public_key()
    if not isinstance(public, rsa.RSAPublicKey):
        raise RemoteError("La TV no presentó un certificado RSA compatible.")
    numbers = public.public_numbers()
    return b"".join(
        v.to_bytes((v.bit_length() + 7) // 8, "big") for v in (numbers.n, numbers.e)
    )


def pairing_proof(identity, peer, code):
    if not re.fullmatch("[0-9a-fA-F]{6}", code):
        raise RemoteError("Escribe los seis caracteres del código de la TV.")
    own_cert = x509.load_pem_x509_certificate(
        identity.split(b"-----END CERTIFICATE-----")[0]
        + b"-----END CERTIFICATE-----\n",
        default_backend(),
    )
    tv_cert = x509.load_der_x509_certificate(peer, default_backend())
    pin = bytes.fromhex(code)
    proof = hashlib.sha256(
        public_parts(own_cert) + public_parts(tv_cert) + pin[1:]
    ).digest()
    if not hmac.compare_digest(proof[:1], pin[:1]):
        raise RemoteError("Código incorrecto. Vuelve a solicitarlo en la TV.")
    return proof


class Credentials:
    """One TV per installation. Never store a private key inside the notebook."""

    def __init__(self, folder):
        self.folder = folder
        self.key = folder / "identity.pem"
        self.pin = folder / "peer.sha256"

    def save(self, path, data):
        self.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=self.folder, delete=False) as f:
            f.write(data)
        try:
            os.replace(f.name, path)
        finally:
            if os.path.exists(f.name):
                os.unlink(f.name)

    def identity(self):
        if not self.key.exists():
            self.save(self.key, new_identity())
        return self.key.read_bytes()

    def forget(self):
        for path in (self.pin, self.key):
            if path.exists():
                path.unlink()


KEY_CODES = {
    "up": 19,
    "down": 20,
    "left": 21,
    "right": 22,
    "ok": 23,
    "home": 3,
    "back": 4,
    "settings": 176,
    "louder": 24,
    "quieter": 25,
    "mute": 164,
    "source": 178,
    "play": 126,
    "pause": 127,
    "rewind": 89,
    "forward": 90,
    "off": 223,
    "on": 224,
    "channelup": 166,
    "channeldown": 167,
    **{str(i): 7 + i for i in range(10)},
    **{"hdmi" + str(i): 242 + i for i in range(1, 5)},
}


class PhoneRemote:
    def __init__(self, credentials, notify):
        self.credentials = credentials
        self.notify = notify
        self.writer = None
        self.reader = None
        self.listener = None
        self.expiry = None
        self.features = 0
        self.ready = False
        self.pending = False
        self.peer = b""
        self.ip = ""

    def close(self):
        if self.expiry:
            self.expiry.cancel()
            self.expiry = None
        if self.listener:
            self.listener.cancel()
            self.listener = None
        if self.writer:
            self.writer.close()
        self.writer = self.reader = None
        self.ready = self.pending = False
        self.features = 0

    async def open(self, ip, port):
        self.close()
        self.ip = local_address(ip)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        # The TV uses a self-signed certificate. The TV-displayed code binds
        # the pairing certificate. Check that pin before any remote message.
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        self.credentials.identity()
        context.load_cert_chain(str(self.credentials.key))
        self.reader, self.writer = await asyncio.open_connection(
            self.ip, port, ssl=context, server_hostname=self.ip
        )
        self.peer = self.writer.get_extra_info("ssl_object").getpeercert(
            binary_form=True
        )
        if not self.peer:
            self.close()
            raise RemoteError("La TV no presentó un certificado.")

    async def exchange(self, request, payload, response):
        header = field(1, 2) + field(2, 200)
        await write_frame(self.writer, header + field(request, payload))
        reply = await receive(self.reader)
        if reply.get(2) != 200 or response not in reply:
            raise RemoteError("La TV rechazó la vinculación. Solicita un nuevo código.")

    async def request_code(self, ip):
        await self.open(ip, 6467)
        await self.exchange(
            10, field(1, b"atvremote") + field(2, b"Universal Smart Remote"), 11
        )
        encoding = field(1, 3) + field(2, 6)
        await self.exchange(20, field(1, encoding) + field(3, 1), 20)
        await self.exchange(30, field(1, encoding) + field(2, 1), 31)
        self.pending = True

        def expire():
            self.close()
            self.notify("El código ha caducado. Solicita otro.")

        self.expiry = asyncio.get_running_loop().call_later(120, expire)
        self.notify("Introduce los 6 caracteres que aparecen en la TCL.")

    async def confirm(self, code):
        if not self.pending:
            raise RemoteError("Primero solicita un código.")
        self.expiry.cancel()
        proof = pairing_proof(self.credentials.identity(), self.peer, code.strip())
        await self.exchange(40, field(1, proof), 41)
        self.credentials.save(self.credentials.pin, hashlib.sha256(self.peer).digest())
        await self.connect(self.ip)

    async def connect(self, ip):
        if not self.credentials.pin.exists() or not self.credentials.key.exists():
            raise RemoteError("Primero solicita un código para vincular la TV.")
        pin = self.credentials.pin.read_bytes()
        await self.open(ip, 6466)
        if not hmac.compare_digest(hashlib.sha256(self.peer).digest(), pin):
            self.close()
            raise RemoteError(
                "El certificado de la TV cambió. Confirma la IP y vuelve a vincular."
            )
        while not self.ready:
            await self.handle(await receive(self.reader))
        self.listener = asyncio.create_task(self.listen())

    async def handle(self, msg):
        if 1 in msg:
            self.features = fields(msg[1]).get(1, 0) & (1 | 2 | 32 | 64 | 512)
            if not self.features & 2:
                raise RemoteError("La TV no permite teclas de mando.")
            info = (
                field(3, 1)
                + field(4, b"1")
                + field(5, b"atvremote")
                + field(6, b"1.0.0")
            )
            await write_frame(
                self.writer, field(1, field(1, self.features) + field(2, info))
            )
        elif 2 in msg:
            await write_frame(self.writer, field(2, field(1, self.features)))
        elif 8 in msg:
            await write_frame(self.writer, field(9, field(1, fields(msg[8]).get(1, 0))))
        elif 40 in msg and self.features & 2:
            self.ready = True
            self.notify(
                "Conectada" if fields(msg[40]).get(1) else "Conectada · en reposo"
            )
        elif 3 in msg:
            raise RemoteError("La TV comunicó un error de protocolo.")

    async def listen(self):
        try:
            while True:
                await self.handle(await asyncio.wait_for(receive(self.reader), 60))
        except asyncio.CancelledError:
            return
        except Exception:
            self.listener = None
            self.close()
            self.notify("Conexión interrumpida. Pulsa Conectar.")

    async def send(self, key, package=""):
        if not self.ready:
            raise RemoteError("Pulsa Conectar.")
        if key == "app":
            if not self.features & 512 or not re.fullmatch(
                r"[a-zA-Z]\w*(\.[a-zA-Z]\w*)+", package, re.ASCII
            ):
                raise RemoteError("Comprueba el identificador de paquete Android.")
            message = field(90, field(1, ("market://launch?id=" + package).encode()))
        else:
            message = field(10, field(1, KEY_CODES[key]) + field(2, 3))
        await write_frame(self.writer, message)
