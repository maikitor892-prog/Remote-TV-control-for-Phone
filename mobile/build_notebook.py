"""Generate an offline, single-file Carnets notebook. No user state is embedded."""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "Mando-TCL.ipynb"


def build():
    client = (HERE / "remote_v2.py").read_text(encoding="utf-8")
    panel = (HERE / "controls.py").read_text(encoding="utf-8")
    bridge = "from mobile.remote_v2 import Credentials, PhoneRemote, RemoteError"
    if bridge not in panel:
        raise ValueError("Check the notebook bridge")
    code = (
        client
        + "\n"
        + panel.replace(bridge, "").replace("import asyncio\n", "")
        + """

if "_smart_remote" in globals():
    globals()["_smart_remote"].close()
_smart_remote = launch()
"""
    )
    intro = """### Mando TCL · iPhone
En **Carnets** elige **Run All / Ejecutar todo**. Si aparece el código, el mando queda debajo.
Usa tu Wi-Fi y permite **Red local**. Escribe la IP de la TCL y pulsa **Pedir código**.
La próxima vez pulsa **Conectar**. No compartas tu copia tras usarla."""
    return dict(
        nbformat=4,
        nbformat_minor=5,
        metadata={
            "kernelspec": dict(
                name="python3", display_name="Python 3", language="python"
            ),
            "language_info": dict(name="python"),
        },
        cells=[
            dict(
                cell_type="markdown",
                id="inicio",
                metadata={},
                source=intro.splitlines(True),
            ),
            dict(
                cell_type="code",
                id="mando",
                metadata={
                    "jupyter": {"source_hidden": True},
                    "hide_input": True,
                    "scrolled": False,
                },
                execution_count=None,
                outputs=[],
                source=code.splitlines(True),
            ),
        ],
    )


if __name__ == "__main__":
    OUT.write_text(
        json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
