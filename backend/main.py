import asyncio
import hmac
import logging
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import (
    FastAPI,
    HTTPException,
    Request,
    Response,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from ai.local import Speech, interpret, translate
from automation.scheduler import Scheduler
from discovery.scan import discover
from security.local import Access, digest

from .hub import Hub, public, validate
from .models import Action, Details, Id, Intent, Login, Packages, Pair, Profile, Routine


def create(store, network):
    listeners = set()

    def changed():
        for event in listeners:
            event.set()

    hash_slots = asyncio.Semaphore(2)
    access = Access(network)
    hub = Hub(store, network, changed)

    scheduler = Scheduler(hub)
    speech = Speech()

    @asynccontextmanager
    async def lifespan(app):
        tasks = [asyncio.create_task(hub.poll()), asyncio.create_task(scheduler.loop())]
        try:
            yield
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            await scheduler.close()
            await hub.close()

    app = FastAPI(
        title="Universal Smart Remote",
        version="1.0",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
    )
    app.state.hub = hub
    app.middleware("http")(access.guard)

    @app.exception_handler(RequestValidationError)
    async def bad_input(request, exc):
        return JSONResponse({"detail": "Revisa los campos y sus límites."}, 422)

    @app.post("/api/login")
    async def login(data: Login, response: Response):
        account = store.get("users", data.name)
        async with hash_slots:
            actual = await asyncio.to_thread(
                digest,
                data.password.get_secret_value(),
                account["salt"] if account else "00" * 16,
            )
        if not account or not hmac.compare_digest(account["hash"], actual):
            logging.warning("Inicio de sesión rechazado")
            raise HTTPException(401, "Usuario o contraseña incorrectos.")
        access.issue(data.name, response)
        return {"ok": True}

    @app.post("/api/logout")
    async def logout(request: Request, response: Response):
        access.sessions.pop(request.cookies.get("sid"), None)
        response.delete_cookie("sid")
        changed()
        return {}

    @app.get("/api/state")
    async def state(request: Request):
        user = access.user(request)
        return dict(
            voice=bool(speech.path),
            ollama=bool(os.getenv("OLLAMA_MODEL")),
            user=user,
            network=str(network.net),
            devices=[public(d) for d in hub.tvs.values()],
            profile=store.get("profiles", user) or Profile().model_dump(),
            routines=store.all("rules"),
            clock=time.strftime("%H:%M"),
        )

    @app.put("/api/profile")
    async def profile(request: Request, p: Profile):
        for name, a in p.shortcuts.items():
            if not name.strip() or len(name) > 64 or a.delay or a.device == "all":
                raise HTTPException(
                    422, "Elige un nombre y una acción individual sin espera."
                )
            if a.device in hub.tvs:
                validate(hub.tv(a.device), a)
        store.put("profiles", access.user(request), p.model_dump())
        changed()
        return {}

    @app.post("/api/discover")
    async def scan():
        if network.host == "127.0.0.1":
            raise HTTPException(
                409, "Selecciona una interfaz de red privada al iniciar."
            )
        if not access.allow("discover", 1, 8):
            raise HTTPException(429, "Espera ocho segundos para buscar.")
        return await discover(network)

    @app.post("/api/pair")
    async def pair(p: Pair, request: Request):
        if not access.allow("pair", 12, 60):
            raise HTTPException(429, "Espera antes de volver a vincular.")
        return await hub.pair(p, access.user(request))

    @app.put("/api/devices/{uid}")
    async def edit(uid: Id, p: Details):
        hub.tv(uid)
        async with hub.locks[uid]:
            d = hub.tv(uid)
            d.update(p.model_dump())
            hub.save(d)
            return public(d)

    @app.put("/api/devices/{uid}/packages")
    async def packages(uid: Id, p: Packages):
        hub.tv(uid)
        async with hub.locks[uid]:
            d = hub.tv(uid)
            if d["protocol"] != "android":
                raise HTTPException(422, "Solo Android TV Remote v2.")
            d["apps"] = p.apps
            d["keys"] = [k for k in d["keys"] if k != "app"] + (
                ["app"] if p.apps else []
            )
            hub.save(d)
            return public(d)

    @app.delete("/api/devices/{uid}")
    async def delete(uid: Id):
        await hub.forget(uid)
        return {}

    @app.post("/api/devices/{uid}/probe")
    async def probe(uid: Id):
        return await hub.operation(uid, full=True)

    @app.post("/api/devices/{uid}/command")
    async def command(uid: str, a: Action):
        return await hub.operation(uid, a)

    @app.post("/api/routines")
    async def add(r: Routine):
        return scheduler.add(r)

    @app.post("/api/routines/{uid}")
    async def start(uid: Id):
        scheduler.start(uid)
        return {}

    @app.delete("/api/routines/{uid}")
    async def remove(uid: Id):
        scheduler.remove(uid)
        return {}

    @app.post("/api/interpret")
    async def assistant(p: Intent):
        text = await translate(p.text) if p.ollama else p.text
        return interpret(hub, p.device, text)

    @app.post("/api/voice")
    async def voice(request: Request):
        if not speech.path:
            raise HTTPException(409, "Configura Vosk.")
        if speech.lock.locked():
            raise HTTPException(429, "Reconocimiento en curso.")
        audio = await request.body()
        if len(audio) % 2:
            raise HTTPException(422, "Se requiere PCM 16 bits mono.")
        async with speech.lock:
            return {"text": await asyncio.to_thread(speech.transcribe, audio)}

    @app.websocket("/events")
    async def events(ws: WebSocket):
        if not network.valid(ws) or not access.user(ws) or len(listeners) >= 64:
            return await ws.close(code=1008)
        await ws.accept()
        event = asyncio.Event()
        listeners.add(event)
        try:
            while access.user(ws):
                try:
                    await asyncio.wait_for(event.wait(), 15)
                except TimeoutError:
                    pass
                event.clear()
                if not access.user(ws):
                    break
                await ws.send_text("refresh")
                if await asyncio.wait_for(ws.receive_text(), 10) != "ack":
                    break
            await ws.close(code=1008)
        except (WebSocketDisconnect, TimeoutError, KeyError, RuntimeError):
            pass
        finally:
            listeners.discard(event)

    dist = Path(__file__).resolve().parents[1] / "frontend/dist"
    if dist.exists():
        app.mount("/", StaticFiles(directory=dist, html=True))
    return app
