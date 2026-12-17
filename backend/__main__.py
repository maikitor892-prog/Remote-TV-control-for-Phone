import getpass
import os
import sys
from pathlib import Path

import qrcode
import uvicorn
from dotenv import load_dotenv

from backend.main import create
from backend.store import Store
from security.local import Network, interfaces


def add_user(db):
    print("Crea una cuenta local o cambia su contraseña.")
    name = input("Usuario (letras, números, - o _): ").strip()
    password = getpass.getpass("Contraseña (12 a 128 caracteres): ")
    if password != getpass.getpass("Repite la contraseña: "):
        raise SystemExit("Las contraseñas no coinciden.")
    db.account(name, password)
    print("Cuenta guardada.")


def select():
    options = dict(interfaces())
    value = os.getenv("REMOTE_HOST", "")
    if value == "127.0.0.1":
        return value, 24
    if value and value not in options:
        raise SystemExit("REMOTE_HOST no coincide con una interfaz privada local.")
    if not options:
        print("Sin interfaz privada. Modo local sin acceso a televisiones.")
        return "127.0.0.1", 24
    if not value:
        if len(options) > 1:
            print(
                "Selecciona la red doméstica. Si usas Docker define REMOTE_HOST en .env."
            )
            for i, ip in enumerate(options):
                print(i + 1, ip)
            index = int(input("Número de interfaz: "))
            if not 1 <= index <= len(options):
                raise SystemExit("Selección no válida")
            value = list(options)[index - 1]
        else:
            value = next(iter(options))
    return value, options[value]


def main():
    os.umask(0o077)
    load_dotenv(".env")
    db = Store(Path(".data"))
    if "account" in sys.argv:
        add_user(db)
        return
    if not db.all("users"):
        add_user(db)
    host, prefix = select()
    cert, key = os.getenv("TLS_CERT") or None, os.getenv("TLS_KEY") or None
    if bool(cert) != bool(key):
        raise SystemExit("Configura TLS_CERT y TLS_KEY juntos.")
    network = Network(host, prefix, int(os.getenv("REMOTE_PORT") or 8765), bool(cert))
    print("Universal Smart Remote · abre esta dirección desde la misma red:")
    print(network.url, flush=True)
    if not cert:
        print(
            "HTTP sin cifrar. Usa una red de confianza. Consulta HTTPS en docs/instalacion.md."
        )
    qr = qrcode.QRCode(border=2)
    qr.add_data(network.url)
    try:
        qr.print_ascii(invert=True)
    except UnicodeEncodeError:
        print("Terminal sin caracteres para mostrar el QR.")
    uvicorn.run(
        create(db, network),
        host=host,
        port=network.port,
        ssl_keyfile=key,
        ssl_certfile=cert,
        access_log=False,
        proxy_headers=False,
        ws_max_size=128,
        limit_concurrency=128,
        log_level="warning",
    )


if __name__ == "__main__":
    main()
