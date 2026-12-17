import asyncio
import json
import os
import re
import unicodedata

import httpx
from fastapi import HTTPException

from backend.hub import validate
from backend.models import Step


def norm(s):
    return " ".join(
        "".join(
            c
            for c in unicodedata.normalize("NFD", s.lower())
            if not unicodedata.combining(c)
        )
        .strip(" .!?¿¡")
        .split()
    )


def interpret(hub, uid, text):
    tv = hub.tv(uid)
    q = norm(text)
    key = None
    value = ""
    delay = 0
    target = uid
    if re.fullmatch(
        r"(sube|subir|puja|apujar|raise|increase)( el| the)? (volumen|volum|volume)|volume up",
        q,
    ):
        key = "louder"
    elif re.fullmatch(
        r"(baja|bajar|baixa|abaixar|lower|decrease)( el| the)? (volumen|volum|volume)|volume down",
        q,
    ):
        key = "quieter"
    elif m := re.fullmatch(
        r"(?:(?:pon|posa|set|ajusta) )?(?:(?:el|the) )?(?:volumen|volum|volume) (?:(?:al|a|to) )?([0-9]{1,3})(?: ?%| por ciento| per cent| percent)?",
        q,
    ):
        key, value = "volume", m[1]
    elif m := re.fullmatch(
        r"(?:cambia a |canvia a |switch to |pon |posa )?hdmi ?([1-4])", q
    ):
        key = "hdmi" + m[1]
    elif re.fullmatch(
        r"(?:apaga|apagar|turn off|switch off) (?:todas las|totes les|all)(?: tvs| televisores| televisiones| televisions)?",
        q,
    ):
        key, target = "off", "all"
        if not any("off" in t["keys"] for t in hub.tvs.values()):
            raise HTTPException(422, "No hay apagado explícito compatible.")
    elif m := re.fullmatch(
        r"(?:apaga|apagar|turn off|switch off)(?: (?:la |the )?(?:television|televisio|tele|tv))?(?: (?:dentro de|en|d'aqui a|in) ([0-9]{1,4}) (?:minutos?|minuts?|minutes?))?",
        q,
    ):
        key = "off"
        delay = int(m[1] or 0)
        if m[1] and not 1 <= delay <= 10080:
            raise HTTPException(422, "Tiempo fuera de rango.")
    elif re.fullmatch(
        r"(enciende|engega|encen|turn on)( (la |the )?(television|televisio|tele|tv))?",
        q,
    ):
        key = "on" if "on" in tv["keys"] else "wake"
    elif q in ("silencio", "silencia", "silenci", "mute"):
        key = "mute"
    elif m := re.fullmatch(r"(?:abre|obrir|obre|open|launch) (.+)", q):

        def canonical(s):
            return norm(s).replace(" plus", "+").replace(" ", "")

        found = [k for k, v in tv["apps"].items() if canonical(v) == canonical(m[1])]
        if len(found) != 1:
            raise HTTPException(
                422, "No hay una coincidencia única en el catálogo de la TV."
            )
        key, value = "app", found[0]
    else:
        name = re.sub(
            r"^(?:(?:pon|posa|activa|run|start|set|turn on) )?(?:(?:el|the) )?", "", q
        )
        if name in ("modo cine", "mode cinema", "cinema mode", "movie mode"):
            name = "modo cine"
        found = [r for r in hub.store.all("rules") if norm(r["name"]) == name]
        if len(found) == 1:
            return {
                "routine": found[0]["id"],
                "name": found[0]["name"],
                "steps": found[0]["steps"],
            }
        raise HTTPException(
            422,
            "Orden desconocida. Para los modos crea antes una rutina con ese nombre.",
        )
    step = Step(device=target, key=key, value=value)
    if target != "all":
        validate(tv, step)
    return {"step": step.model_dump(), "minutes": delay}


async def translate(text):
    model = os.getenv("OLLAMA_MODEL")
    if not model:
        raise HTTPException(409, "Ollama no está configurado.")
    try:
        async with httpx.AsyncClient(trust_env=False, timeout=25) as client:
            response = await client.post(
                "http://127.0.0.1:11434/api/generate",
                json={
                    "model": model,
                    "stream": False,
                    "system": "Rewrite one TV command in Spanish. Only return one of: sube el volumen, baja el volumen, pon el volumen al N%, abre NAME, apaga la television dentro de N minutos, cambia a HDMI N, apaga todas, or desconocido. Never add actions.",
                    "prompt": text,
                    "options": {"num_predict": 40},
                },
            )
            response.raise_for_status()
            return response.json()["response"][:100]
    except Exception:
        raise HTTPException(502, "Comprueba Ollama y el modelo local.") from None


class Speech:
    def __init__(self):
        self.path = os.getenv("VOSK_MODEL")
        self.model = None
        self.lock = asyncio.Lock()

    def transcribe(self, data):
        try:
            from vosk import KaldiRecognizer, Model, SetLogLevel

            SetLogLevel(-1)
            if not self.model:
                self.model = Model(self.path)
            recognizer = KaldiRecognizer(self.model, 16000)
            recognizer.AcceptWaveform(data)
            return json.loads(recognizer.FinalResult())["text"]
        except Exception:
            raise HTTPException(
                503, "Comprueba la instalación de Vosk y la ruta del modelo."
            ) from None
