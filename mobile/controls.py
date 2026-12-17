"""Touch controls hosted in Carnets, inside the local IPython kernel."""

import asyncio
from html import escape
from pathlib import Path

import ipywidgets as widgets
from IPython.display import display

from mobile.remote_v2 import Credentials, PhoneRemote, RemoteError


def phone_folder():
    # Keep secrets in the application container, never in the folder of the notebook.
    home = Path.home().resolve()
    for path in (home, *home.parents):
        if path.name in ("Documents", "Library"):
            home = path.parent
            break
    return home / "Library" / "Application Support" / "UniversalSmartRemote"


def row(*items):
    return widgets.HBox(
        items, layout=widgets.Layout(width="100%", align_items="center")
    )


def button(text, icon=""):
    return widgets.Button(
        description=text,
        icon=icon,
        layout=widgets.Layout(
            flex="1 1 0", min_width="0px", height="46px", margin="3px"
        ),
    )


def input_box(placeholder, hide=False):
    cls = widgets.Password if hide else widgets.Text
    return cls(
        placeholder=placeholder,
        layout=widgets.Layout(
            width="100%", height="42px", margin="3px", min_width="0px"
        ),
    )


def visible(widget, yes):
    widget.layout.display = "" if yes else "none"


class PhonePanel:
    def __init__(self, folder):
        self.creds = Credentials(folder)
        self.remote = PhoneRemote(self.creds, self.status)
        self.task = None
        self.ip = input_box("IP de la TCL · Ajustes → Red")
        self.code = input_box("Código de 6 caracteres", True)
        self.connect_button = button("Conectar", "wifi")
        self.pair_button = button("Pedir código")
        self.confirm_button = button("Vincular", "check")
        self.done = button("Desconectar")
        self.erase = button("Olvidar TV")
        self.erase_confirm = widgets.Checkbox(
            value=False,
            description="Eliminar vínculo local",
            indent=False,
            layout=widgets.Layout(width="100%"),
        )
        self.info = widgets.HTML()
        self.buttons = {}
        self.package = input_box("Identificador de paquete Android")
        self.address_file = folder / "address"
        if self.address_file.exists():
            self.ip.value = self.address_file.read_text()[:15]

        def control(key, title, icon=""):
            b = button(title, icon)
            b.tooltip = (
                title
                or {
                    "up": "Arriba",
                    "down": "Abajo",
                    "left": "Izquierda",
                    "right": "Derecha",
                    "settings": "Ajustes",
                    "play": "Reproducir",
                    "pause": "Pausa",
                    "rewind": "Retroceder",
                    "forward": "Avanzar",
                }[key]
            )
            b.on_click(lambda _: self.submit(key))
            self.buttons[key] = b
            return b

        controls = widgets.VBox(
            [
                row(
                    control("source", "Entrada"),
                    control("up", "", "chevron-up"),
                    control("settings", "", "cog"),
                ),
                row(
                    control("left", "", "chevron-left"),
                    control("ok", "OK"),
                    control("right", "", "chevron-right"),
                ),
                row(
                    control("back", "Atrás"),
                    control("down", "", "chevron-down"),
                    control("home", "Inicio"),
                ),
                row(
                    control("louder", "Vol +"),
                    control("mute", "Silencio"),
                    control("channelup", "Canal +"),
                ),
                row(
                    control("quieter", "Vol −"),
                    control("play", "", "play"),
                    control("channeldown", "Canal −"),
                ),
                row(
                    control("rewind", "", "backward"),
                    control("pause", "", "pause"),
                    control("forward", "", "forward"),
                ),
                row(control("on", "Despertar"), control("off", "Reposo", "power-off")),
            ]
        )
        self.buttons["ok"].add_class("usr-accent")
        self.buttons["off"].add_class("usr-power")
        numbers = widgets.VBox(
            [
                row(*(control(str(n), str(n)) for n in group))
                for group in ((1, 2, 3), (4, 5, 6), (7, 8, 9), (0,))
            ]
        )
        sources = widgets.VBox(
            [
                row(*(control("hdmi" + str(n), "HDMI " + str(n)) for n in group))
                for group in ((1, 2), (3, 4))
            ]
        )
        apps = widgets.VBox([self.package, control("app", "Solicitar apertura")])
        apps.children[1].layout.flex = "none"
        self.extra = widgets.Accordion(
            children=[numbers, sources, apps], selected_index=None
        )
        for i, title in enumerate(
            ["Teclado numérico", "Entradas HDMI", "Paquete instalado"]
        ):
            self.extra.set_title(i, title)
        self.remote_view = widgets.VBox([controls, self.extra, row(self.done)])
        self.pair_view = widgets.VBox([self.code, row(self.confirm_button)])
        self.address_view = widgets.VBox(
            [self.ip, row(self.connect_button, self.pair_button)]
        )
        self.forget_view = widgets.VBox([self.erase_confirm, row(self.erase)])
        self.erase.disabled = True
        self.erase_confirm.observe(
            lambda change: setattr(self.erase, "disabled", not change["new"]),
            names="value",
        )
        for b, action in [
            (self.connect_button, "connect"),
            (self.pair_button, "pair"),
            (self.confirm_button, "confirm"),
            (self.done, "stop"),
            (self.erase, "forget"),
        ]:
            b.on_click(lambda _, action=action: self.submit(action))
        self.view = widgets.VBox(
            [
                widgets.HTML("""<style>
            .code_cell:has(.usr-card) .input {max-height:72px;overflow:auto}
            .code_cell:has(.usr-card) .output_scroll {height:auto;max-height:none}
            .code_cell:has(.usr-card) .output_subarea {max-width:100%;width:100%}
            .usr-card {background:#171c25;border-radius:22px;padding:12px;color:#edf2fc;box-sizing:border-box;font-family:system-ui,sans-serif}
            .usr-card .widget-button {background:#2b3342;color:#fff;border-radius:14px;box-shadow:none;padding:0 3px;font-size:14px;font-weight:600;white-space:nowrap}
            .usr-card .widget-button:active {background:#49536b;transform:scale(.95)}
            .usr-card .widget-button.usr-accent {background:#c5f780;color:#1c2611}
            .usr-card .widget-button.usr-power {color:#ffaaa8}
            .usr-card input[type=text],.usr-card input[type=password]{border-radius:12px;color:#161c25;background:#fff;font-size:16px}
            .usr-card .p-Collapse,.usr-card .lm-Collapse,.usr-card .p-Collapse-header,.usr-card .lm-Collapse-header {background:#232b38;color:#edf2fc;border:0;border-radius:10px}
            .usr-card .p-Collapse-header,.usr-card .lm-Collapse-header {padding:10px!important;min-height:42px}
            .usr-card .widget-label,.usr-card label {color:#edf2fc}
            .usr-card .widget-button:disabled {opacity:.45}
            </style><div style="font-size:11px;letter-spacing:1.6px;color:#c5f780">UNIVERSAL SMART REMOTE</div>
            <div style="font-size:21px;color:white;font-weight:650;margin-top:3px">TCL · Google TV</div>"""),
                self.info,
                self.address_view,
                self.pair_view,
                self.remote_view,
                self.forget_view,
            ],
            layout=widgets.Layout(width="100%", max_width="410px"),
        )
        self.view.add_class("usr-card")
        self.status(
            "Pulsa Conectar para recuperar el vínculo."
            if self.creds.pin.exists()
            else "Enciende tu TV. Escribe su IP y pulsa Pedir código."
        )

    def status(self, message):
        self.info.value = (
            '<div style="white-space:normal;color:#cdd5e3;font-size:14px">'
            + escape(message)
            + "</div>"
        )
        self.sync()

    def sync(self):
        paired = self.creds.pin.exists()
        busy = self.task is not None and not self.task.done()
        ready = self.remote.ready
        visible(self.address_view, not ready)
        visible(self.pair_view, self.remote.pending)
        visible(self.remote_view, ready)
        visible(self.forget_view, paired and not ready and not self.remote.pending)
        self.ip.disabled = busy or self.remote.pending
        self.connect_button.disabled = busy or not paired or self.remote.pending
        self.pair_button.disabled = busy
        self.confirm_button.disabled = busy
        self.buttons["app"].disabled = not (self.remote.features & 512)

    def submit(self, action):
        if self.task and not self.task.done():
            return
        self.task = asyncio.get_event_loop().create_task(self.perform(action))
        self.sync()

    async def perform(self, action):
        try:
            if action == "stop":
                self.remote.close()
                self.status("Desconectada. Puedes volver a conectar.")
            elif action == "forget" and self.erase_confirm.value:
                self.remote.close()
                self.creds.forget()
                if self.address_file.exists():
                    self.address_file.unlink()
                self.ip.value = ""
                self.erase_confirm.value = False
                self.status("Vínculo local eliminado. Revócalo también en la TV.")
            elif action in ("pair", "confirm", "connect"):
                code = self.code.value
                self.code.value = ""
                self.status("Conectando… Permite el acceso a la red local.")
                if action == "pair":
                    op = self.remote.request_code(self.ip.value)
                elif action == "confirm":
                    op = self.remote.confirm(code)
                else:
                    op = self.remote.connect(self.ip.value)
                await asyncio.wait_for(op, 20)
                if self.remote.ready:
                    self.creds.save(self.address_file, self.remote.ip.encode())
            else:
                await asyncio.wait_for(
                    self.remote.send(action, self.package.value.strip()), 4
                )
                if action == "app":
                    self.status("Solicitud enviada. Comprueba la pantalla de la TV.")
        except RemoteError as error:
            if action != "app":
                self.remote.close()
            self.status(str(error))
        except (OSError, asyncio.TimeoutError, asyncio.IncompleteReadError):
            self.remote.close()
            self.status(
                "Sin conexión. Revisa la IP, la Wi-Fi, el permiso de Red local y Android TV Remote Service. Si la TV olvidó el mando, pide otro código."
            )
        except Exception as error:
            self.remote.close()
            self.status(
                "No se completó la operación ("
                + type(error).__name__
                + "). Actualiza Carnets y la TV."
            )
        finally:
            self.task = None
            self.sync()

    def close(self):
        if self.task:
            self.task.cancel()
        self.remote.close()
        self.view.close()


def launch():
    panel = PhonePanel(phone_folder())
    display(panel.view)
    return panel
