import httpx


class Unsupported(Exception):
    pass


class Denied(Exception):
    pass


class Adapter:
    def __init__(self, d):
        self.d = d
        self.ip = d["ip"]
        self.secret = d.setdefault("private", {})

    async def close(self):
        pass

    def describe(self, model, keys, apps=None, state="", maker=""):
        self.d.update(
            model=str(model or self.d["protocol"])[:96],
            maker=maker,
            state=str(state or "")[:80],
            keys=sorted(set(keys)),
            apps=apps or {},
        )
        if apps:
            self.d["keys"].append("app")


class HTTP(Adapter):
    port = 80

    async def request(self, path, method="GET", **kwargs):
        async with httpx.AsyncClient(
            trust_env=False, timeout=3, headers={"Accept-Encoding": "identity"}
        ) as client:
            async with client.stream(
                method, f"http://{self.ip}:{self.port}{path}", **kwargs
            ) as r:
                if r.status_code in (401, 403):
                    raise Denied
                if r.status_code in (404, 405):
                    raise Unsupported
                r.raise_for_status()
                if r.headers.get("content-encoding", "identity") != "identity":
                    raise Unsupported
                data = bytearray()
                async for chunk in r.aiter_raw():
                    if len(data) + len(chunk) > 1048576:
                        raise Unsupported
                    data.extend(chunk)
                return bytes(data)
