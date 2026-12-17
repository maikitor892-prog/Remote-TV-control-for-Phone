"""One-shot multicast discovery. Never follow URLs supplied by responders."""

import asyncio
import socket

from fastapi import HTTPException
from zeroconf import IPVersion, ServiceStateChange
from zeroconf.asyncio import AsyncServiceBrowser, AsyncServiceInfo, AsyncZeroconf

SERVICES = {
    "_androidtvremote2._tcp.local.": "android",
    "_googlecast._tcp.local.": "",
    "_roku-ecp._tcp.local.": "roku",
}
HINTS = {
    "roku": "roku",
    "samsung": "samsung",
    "webos": "webos",
    "lge": "webos",
    "bravia": "sony",
    "philips": "philips",
}


def candidate(net, ip, name, protocol, model="", maker=""):
    try:
        net.target(ip)
    except (HTTPException, ValueError):
        return None
    return dict(
        ip=ip,
        name=name[:64] or ip,
        protocol=protocol,
        model=model[:64],
        maker=maker[:48],
    )


def parse(net, ip, packet):
    lines = packet.decode("latin1").splitlines()
    if not lines or " 200 " not in lines[0]:
        return
    headers = {
        k.lower(): v.strip() for k, _, v in (line.partition(":") for line in lines[1:])
    }
    info = headers.get("server", "")
    raw = (info + " " + headers.get("st", "") + " " + headers.get("usn", "")).lower()
    for hint, protocol in HINTS.items():
        if hint in raw:
            return candidate(net, ip, info or protocol, protocol, maker=hint.upper())


async def ssdp(net):
    out = []
    loop = asyncio.get_running_loop()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setblocking(False)
        s.bind((net.host, 0))
        s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 1)
        s.setsockopt(
            socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(net.host)
        )
        for st in ("roku:ecp", "ssdp:all"):
            packet = f'M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: "ssdp:discover"\r\nMX: 2\r\nST: {st}\r\n\r\n'
            await loop.sock_sendto(s, packet.encode(), ("239.255.255.250", 1900))
        try:
            async with asyncio.timeout(3):
                for _ in range(256):
                    data, (ip, _) = await loop.sock_recvfrom(s, 8192)
                    if item := parse(net, ip, data):
                        out.append(item)
        except TimeoutError:
            pass
    return out


async def mdns(net):
    out = []
    z = AsyncZeroconf(interfaces=[net.host], ip_version=IPVersion.V4Only)
    pending = []

    async def resolve(t, name):
        info = AsyncServiceInfo(t, name)
        if await info.async_request(z.zeroconf, 1200):
            props = info.decoded_properties
            for ip in info.parsed_addresses(IPVersion.V4Only):
                item = candidate(
                    net,
                    ip,
                    props.get("fn") or name.removesuffix("." + t),
                    SERVICES[t],
                    props.get("md") or "",
                )
                if item:
                    out.append(item)

    def found(zeroconf, service_type, name, state_change):
        if state_change == ServiceStateChange.Added and len(pending) < 64:
            pending.append(asyncio.create_task(resolve(service_type, name)))

    try:
        browser = AsyncServiceBrowser(z.zeroconf, list(SERVICES), handlers=[found])
        await asyncio.sleep(2)
        await browser.async_cancel()
        await asyncio.gather(*pending, return_exceptions=True)
    finally:
        await z.async_close()
    return out


async def discover(net):
    results = {}
    failures = []
    for source, items in zip(
        ("SSDP", "mDNS"),
        await asyncio.gather(ssdp(net), mdns(net), return_exceptions=True),
    ):
        if isinstance(items, Exception):
            failures.append(source)
            continue
        for item in items:
            old = results.get(item["ip"], {})
            results[item["ip"]] = {
                **old,
                **{k: v or old.get(k, "") for k, v in item.items()},
            }
    return {"found": list(results.values()), "failed": failures}
