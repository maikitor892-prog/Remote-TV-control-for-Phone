import json
import re
import secrets
import sqlite3

from cryptography.fernet import Fernet

from security.local import digest


class Store:
    def __init__(self, path):
        self.path = path
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
        key = path / "vault.key"
        if not key.exists():
            if (path / "remote.sqlite").exists():
                raise RuntimeError("Restaura vault.key antes de arrancar.")
            with key.open("xb") as f:
                f.write(Fernet.generate_key())
            key.chmod(0o600)
        self.cipher = Fernet(key.read_bytes())
        self.db = sqlite3.connect(
            path / "remote.sqlite", isolation_level=None, check_same_thread=False
        )
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS items(kind TEXT,id TEXT,data BLOB,PRIMARY KEY(kind,id))"
        )

    def get(self, kind, key):
        row = self.db.execute(
            "SELECT data FROM items WHERE kind=? AND id=?", (kind, key)
        ).fetchone()
        return json.loads(self.cipher.decrypt(row[0])) if row else None

    def all(self, kind):
        return [
            json.loads(self.cipher.decrypt(row[0]))
            for row in self.db.execute(
                "SELECT data FROM items WHERE kind=? ORDER BY rowid", (kind,)
            )
        ]

    def put(self, kind, key, data):
        self.db.execute(
            "INSERT INTO items VALUES(?,?,?) ON CONFLICT(kind,id) DO UPDATE SET data=excluded.data",
            (kind, key, self.cipher.encrypt(json.dumps(data).encode())),
        )

    def remove(self, kind, key):
        self.db.execute("DELETE FROM items WHERE kind=? AND id=?", (kind, key))

    def account(self, name, password):
        if (
            not re.fullmatch(r"[a-zA-Z0-9_-]{1,32}", name)
            or not 12 <= len(password) <= 128
        ):
            raise ValueError(
                "Usa un nombre sencillo y una contraseña de 12 a 128 caracteres."
            )
        salt = secrets.token_hex(16)
        self.put("users", name, {"salt": salt, "hash": digest(password, salt)})
