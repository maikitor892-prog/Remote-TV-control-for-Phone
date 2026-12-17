import asyncio
import logging
import re
import socket
import time
import uuid
from collections import defaultdict
from contextlib import suppress

from fastapi import HTTPException

from adapters.android import Android
from adapters.base import Denied, Unsupported
from adapters.philips import Philips
from adapters.roku import Roku
from adapters.samsung import Samsung
from adapters.sony import Sony
from adapters.webos import WebOS

ADAPTERS = {
    "roku": Roku,
    "webos": WebOS,
    "samsung": Samsung,
    "sony": Sony,
    "philips": Philips,
}
log = logging.getLogger("remote")


def validate(d, a):
    k, v = a.key, a.value
    if k not in d["keys"] and not (k == "wake" and d.get("mac")):
        raise HTTPException(422, "Función no disponible en esta TV.")
    valid = {
        "digit": bool(re.fullmatch("[0-9]", v)),
        "text": 0 < len(v) <= 80 and v.isprintable(),
        "app": v in d["apps"],
        "volume": bool(re.fullmatch(r"[0-9]{1,2}|100", v)),
    }
    if not valid.get(k, v == ""):
        raise HTTPException(422, "Valor o aplicación no disponible.")


def public(d):
    return {k: v for k, v in d.items() if k != "private"} | {
        "keys": d["keys"] + (["wake"] if d.get("mac") else [])
    }


def problem(e):
    log.warning("Error de TV (%s)", type(e).__name__)
    if isinstance(e, Denied):
        return HTTPException(
            403,
            "Autorización rechazada o identidad distinta. Verifica la TV y vuelve a vincular.",
        )
    if isinstance(e, Unsupported):
        return HTTPException(
            422, "Función o protocolo rechazado. Comprueba el modelo y los permisos."
        )
    return HTTPException(
        502, "Sin respuesta válida. Comprueba encendido, IP, red y permisos de la TV."
    )


class Hub:
    def __init__(self, store, network, changed):
        self.store, self.network, self.changed = store, network, changed
        self.locks = defaultdict(asyncio.Lock)
        self.pair_lock = asyncio.Lock()
        self.pending = {}
        self.clients = {}
        self.tvs = {d["id"]: d | dict(online=False) for d in store.all("tv")}

    def client(self, d):
        if d["protocol"] == "android":
            return Android(d, self.store.path)
        return ADAPTERS[d["protocol"]](d)

    def tv(self, uid):
        if uid not in self.tvs:
            raise HTTPException(404, "Televisión no encontrada.")
        return self.tvs[uid]

    def save(self, d):
        self.store.put("tv", d["id"], d)
        self.tvs[d["id"]] = d
        self.changed()

    async def expire(self, key, client):
        if self.pending.get(key) is client:
            self.pending.pop(key)
            await client.close()

    async def pair(self, p, user):
        ip = self.network.target(str(p.ip))
        uid = p.replace or uuid.uuid4().hex
        async with self.pair_lock, self.locks[uid]:
            if p.replace:
                self.tv(uid)
            if any(d["ip"] == ip and d["id"] != uid for d in self.tvs.values()):
                raise HTTPException(409, "Esta IP ya está guardada.")
            d = p.model_dump(
                mode="json", exclude={"secret", "replace", "consent"}
            ) | dict(id=uid, private={})
            secret = p.secret.get_secret_value()
            if p.protocol == "sony":
                if not re.fullmatch(r"[!-~]{1,128}", secret):
                    raise HTTPException(422, "Indica la PSK configurada en la TV.")
                d["private"]["token"] = secret
            client = self.client(d)
            try:
                async with asyncio.timeout(45):
                    if p.protocol == "android":
                        key = (ip, user)
                        old = self.pending.pop(key, None)
                        if not secret:
                            if old:
                                await old.close()
                            await client.start()
                            self.pending[key] = client
                            asyncio.get_running_loop().call_later(
                                120,
                                lambda: asyncio.create_task(self.expire(key, client)),
                            )
                            return {"pin": True}
                        if not old:
                            raise Denied
                        client = old
                        client.d = d
                        await client.finish(secret)
                    start = time.monotonic()
                    await client.probe()
            except Exception as e:
                await client.close()
                raise problem(e) from None
            if prev := self.clients.pop(uid, None):
                await prev.close()
            self.clients[uid] = client
            d.update(online=True, error="", ms=round(1000 * (time.monotonic() - start)))
            self.save(d)
            return public(d)

    async def operation(self, uid, action=None, full=False):
        if uid == "all":
            if action.key != "off" or action.value:
                raise HTTPException(422, "Solo se permite apagado explícito en grupo.")
            ids = [d["id"] for d in self.tvs.values() if "off" in d["keys"]]
            if not ids:
                raise HTTPException(422, "Ninguna TV admite apagado explícito.")
            results = await asyncio.gather(
                *(self.operation(i, action) for i in ids), return_exceptions=True
            )
            errors = sum(isinstance(r, Exception) for r in results)
            if errors:
                raise HTTPException(
                    502,
                    f"Fallaron {errors} de {len(ids)} apagados. Revisa Diagnóstico.",
                )
            return {"sent": len(ids), "skipped": len(self.tvs) - len(ids)}
        self.tv(uid)
        async with self.locks[uid]:
            d = self.tv(uid)
            self.network.target(d["ip"])
            if action:
                validate(d, action)
                if action.key == "wake":
                    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                        sock.bind((self.network.host, 0))
                        sock.sendto(
                            b"\xff" * 6 + bytes.fromhex(d["mac"].replace(":", "")) * 16,
                            (str(self.network.net.broadcast_address), 9),
                        )
                    return {"sent": 1}
            before = public(d)
            if uid not in self.clients:
                self.clients[uid] = self.client(d)
            client = self.clients[uid]
            start = time.monotonic()
            try:
                async with asyncio.timeout(
                    20 if full or (action and action.key == "text") else 7
                ):
                    if action:
                        await client.send(action.key, action.value)
                    else:
                        await client.probe(full)
                d.update(
                    online=True, error="", ms=round(1000 * (time.monotonic() - start))
                )
            except Exception as e:
                err = problem(e)
                if isinstance(e, Unsupported) and action:
                    d["keys"].remove(action.key)
                else:
                    await client.close()
                    self.clients.pop(uid, None)
                    d["online"] = False
                d.update(error=err.detail, ms=None)
                self.save(d)
                raise err from None
            if (
                full
                or before["keys"] != d["keys"]
                or before["online"] != d["online"]
                or before["error"] != d["error"]
            ):
                self.save(d)
            elif not action:
                self.changed()
            return public(d)

    async def poll(self):
        async def check(uid):
            with suppress(Exception):
                if not self.locks[uid].locked():
                    await self.operation(uid)

        while True:
            await asyncio.gather(*(check(uid) for uid in list(self.tvs)))
            await asyncio.sleep(30)

    async def forget(self, uid):
        self.tv(uid)
        async with self.locks[uid]:
            if client := self.clients.pop(uid, None):
                await client.close()
            self.store.remove("tv", uid)
            self.tvs.pop(uid, None)
            self.changed()

    async def close(self):
        await asyncio.gather(
            *(c.close() for c in [*self.clients.values(), *self.pending.values()]),
            return_exceptions=True,
        )
