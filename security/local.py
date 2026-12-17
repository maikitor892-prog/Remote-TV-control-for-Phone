import hashlib
import logging
import secrets
import time
from collections import defaultdict, deque
from ipaddress import IPv4Address, IPv4Network

import ifaddr
from fastapi import HTTPException
from starlette.responses import JSONResponse

log = logging.getLogger("remote")
PRIVATE = tuple(map(IPv4Network, ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")))


def interfaces():
    for adapter in ifaddr.get_adapters():
        for addr in adapter.ips:
            if addr.is_IPv4 and any(IPv4Address(addr.ip) in n for n in PRIVATE):
                yield addr.ip, max(addr.network_prefix, 24)


class Network:
    def __init__(self, host="127.0.0.1", prefix=24, port=8765, tls=False):
        self.host = host
        self.port = port
        self.tls = tls
        self.net = IPv4Network((host, prefix), strict=False)
        if host != "127.0.0.1" and (
            prefix < 24 or not any(self.net.subnet_of(n) for n in PRIVATE)
        ):
            raise ValueError(
                "Selecciona una interfaz IPv4 privada con prefijo /24 o más específico."
            )
        self.authorities = {f"{h}:{port}" for h in (host, "127.0.0.1", "localhost")}
        self.url = f"{'https' if tls else 'http'}://{host}:{port}"

    def target(self, ip):
        addr = IPv4Address(ip)
        if (
            addr.is_loopback
            or addr not in self.net
            or addr in (self.net.broadcast_address, self.net.network_address)
            or ip in {self.host, *(h for h, _ in interfaces())}
        ):
            raise HTTPException(
                422, "IP fuera de la red permitida o del propio servidor."
            )
        return ip

    def valid(self, req):
        client = req.client.host if req.client else ""
        host = req.headers.get("host", "")
        origin = req.headers.get("origin")
        sensitive = req.scope["type"] == "websocket" or req.method not in (
            "GET",
            "HEAD",
        )
        try:
            local = client == "127.0.0.1" or IPv4Address(client) in self.net
        except ValueError:
            return False
        return (
            local
            and host in self.authorities
            and (
                origin == f"{'https' if self.tls else 'http'}://{host}"
                or (not sensitive and origin is None)
            )
        )


def digest(password, salt):
    return hashlib.scrypt(
        password.encode(),
        salt=bytes.fromhex(salt),
        n=2**15,
        r=8,
        p=3,
        maxmem=64 * 1024**2,
    ).hex()


class Access:
    def __init__(self, network):
        self.network = network
        self.sessions = {}
        self.history = defaultdict(deque)

    def allow(self, key, count, seconds):
        now = time.monotonic()
        q = self.history[key]
        while q and q[0] < now - seconds:
            q.popleft()
        if len(q) >= count:
            return False
        q.append(now)
        return True

    def user(self, req):
        name, until = self.sessions.get(req.cookies.get("sid"), ("", 0))
        return name if until > time.monotonic() else ""

    def issue(self, name, response):
        self.sessions = {
            k: v for k, v in self.sessions.items() if v[1] > time.monotonic()
        }
        token = secrets.token_urlsafe(32)
        self.sessions[token] = (name, time.monotonic() + 43200)
        response.set_cookie(
            "sid",
            token,
            max_age=43200,
            httponly=True,
            samesite="strict",
            secure=self.network.tls,
        )

    async def guard(self, req, call_next):
        def deny(code):
            log.warning("Solicitud denegada (%s)", code)
            return JSONResponse(
                {
                    "detail": {
                        401: "Inicia sesión.",
                        403: "Origen no permitido.",
                        413: "Datos demasiado grandes.",
                        429: "Espera antes de repetir.",
                    }[code]
                },
                code,
            )

        if not self.network.valid(req):
            return deny(403)
        path = req.scope["path"]
        if path.startswith("/api/"):
            login = path == "/api/login"
            if not self.allow(
                (req.client.host, login), 8 if login else 180, 60 if login else 10
            ):
                return deny(429)
            if not login and not self.user(req):
                return deny(401)
            if req.method not in ("GET", "HEAD"):
                if req.headers.get("x-remote") != "1":
                    return deny(403)
                length = req.headers.get(
                    "content-length", "0" if req.method == "DELETE" else ""
                )
                limit = 1000000 if path == "/api/voice" else 65536
                if (
                    not length.isdecimal()
                    or len(length) > 8
                    or int(length) > limit
                    or "transfer-encoding" in req.headers
                ):
                    return deny(413)
        response = await call_next(req)
        response.headers.update(
            {
                "X-Content-Type-Options": "nosniff",
                "X-Frame-Options": "DENY",
                "Referrer-Policy": "no-referrer",
                "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; object-src 'none'",
                "Cache-Control": "no-store",
            }
        )
        return response
