from ipaddress import IPv4Address
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr

Name = Annotated[str, Field(min_length=1, max_length=64, pattern=r"\S")]
Id = Annotated[str, Field(pattern=r"^[a-f0-9]{32}$")]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Login(Input):
    name: Name
    password: SecretStr = Field(max_length=128)


class Details(Input):
    name: Name
    room: str = Field(max_length=48, default="")
    mac: str = Field(pattern=r"^(?:[\da-fA-F]{2}(:[\da-fA-F]{2}){5})?$", default="")


class Pair(Details):
    ip: IPv4Address
    protocol: Literal["roku", "android", "sony", "webos", "samsung", "philips"]
    secret: SecretStr = Field(default=SecretStr(""), max_length=128)
    replace: Id | None = None
    consent: Literal[True]


class Action(Input):
    key: Annotated[str, Field(pattern=r"^[a-z0-9_]{1,24}$")]
    value: str = Field(default="", max_length=512)


class Step(Action):
    device: Id | Literal["all"]
    delay: int = Field(default=0, ge=0, le=3600)


class Routine(Input):
    name: Name
    steps: list[Step] = Field(min_length=1, max_length=24)
    daily: str = Field(default="", pattern=r"^(([01]\d|2[0-3]):[0-5]\d)?$")
    minutes: int = Field(default=0, ge=0, le=10080)


class Intent(Input):
    device: Id
    text: Name
    ollama: bool = False


class Profile(Input):
    favorites: list[str] = Field(default=[], max_length=128)
    shortcuts: dict[str, Step] = Field(default={}, max_length=24)
    last: Id | None = None


Package = Annotated[
    str,
    Field(pattern=r"^[a-zA-Z][a-zA-Z0-9_]*(\.[a-zA-Z][a-zA-Z0-9_]*)+$", max_length=180),
]


class Packages(Input):
    apps: dict[Package, Name] = Field(max_length=100)
