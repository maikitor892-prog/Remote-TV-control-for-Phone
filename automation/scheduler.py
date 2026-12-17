"""One worker. Claim before dispatch to avoid repeating an uncertain action."""

import asyncio
import logging
import time
import uuid
from datetime import datetime, timedelta

from fastapi import HTTPException

from backend.hub import validate
from backend.models import Step


def tomorrow_or_today(clock, now):
    h, m = map(int, clock.split(":"))
    when = datetime.fromtimestamp(now).replace(
        hour=h, minute=m, second=0, microsecond=0
    )
    if when.timestamp() <= now:
        when += timedelta(days=1)
    return when.timestamp()


class Scheduler:
    def __init__(self, hub):
        self.hub = hub
        self.store = hub.store
        self.jobs = {}
        for rule in self.store.all("rules"):
            if rule["running"]:
                self.update(rule, running=False, status="Interrumpida por reinicio")

    def update(self, rule, **changes):
        rule.update(changes)
        self.store.put("rules", rule["id"], rule)
        self.hub.changed()

    def add(self, r):
        if r.minutes and r.daily:
            raise HTTPException(422, "Elige hora o temporizador.")
        if len(self.store.all("rules")) >= 100:
            raise HTTPException(409, "Elimina rutinas antiguas.")
        for a in r.steps:
            if a.device == "all":
                if (
                    a.key != "off"
                    or a.value
                    or not any("off" in d["keys"] for d in self.hub.tvs.values())
                ):
                    raise HTTPException(422, "No hay apagado de grupo compatible.")
            else:
                validate(self.hub.tv(a.device), a)
        now = time.time()
        due = (
            tomorrow_or_today(r.daily, now)
            if r.daily
            else now + r.minutes * 60
            if r.minutes
            else 0
        )
        data = r.model_dump()
        self.update(
            data,
            id=uuid.uuid4().hex,
            next=due,
            status="Programada" if due else "Lista",
            running=False,
        )
        return data

    def start(self, uid, scheduled=False):
        r = self.store.get("rules", uid)
        if not r:
            raise HTTPException(404, "Rutina inexistente.")
        if uid in self.jobs:
            raise HTTPException(409, "La rutina ya se está ejecutando.")
        if scheduled:
            r["next"] = tomorrow_or_today(r["daily"], time.time()) if r["daily"] else 0
        self.update(r, status="Ejecutando", running=True)
        self.jobs[uid] = asyncio.create_task(self.execute(r))

    async def execute(self, r):
        status = "Órdenes enviadas"
        try:
            for i, data in enumerate(r["steps"]):
                step = Step(**data)
                await asyncio.sleep(step.delay)
                result = await self.hub.operation(step.device, step)
                if result.get("skipped"):
                    status = f"Enviadas con {result['skipped']} TV omitidas"
        except HTTPException as e:
            status = f"Paso {i + 1}: {e.detail}"
        except asyncio.CancelledError:
            status = "Interrumpida"
            raise
        except Exception as e:
            logging.error("Error en rutina (%s)", type(e).__name__)
            status = "Error interno. Revisa el servidor."
        finally:
            self.jobs.pop(r["id"], None)
            self.update(r, running=False, status=status)

    def remove(self, uid):
        if uid in self.jobs:
            raise HTTPException(409, "Espera a que termine la secuencia.")
        self.store.remove("rules", uid)
        self.hub.changed()

    def tick(self):
        now = time.time()
        for r in self.store.all("rules"):
            if not r["next"] or r["next"] > now or r["id"] in self.jobs:
                continue
            if now - r["next"] > 90:
                due = tomorrow_or_today(r["daily"], now) if r["daily"] else 0
                self.update(r, next=due, status="Omitida por retraso")
            else:
                self.start(r["id"], True)

    async def loop(self):
        while True:
            try:
                self.tick()
            except Exception as e:
                logging.error("Fallo del planificador (%s)", type(e).__name__)
            await asyncio.sleep(1)

    async def close(self):
        pending = list(self.jobs.values())
        for job in pending:
            job.cancel()
        await asyncio.gather(*pending, return_exceptions=True)
