import os
import tempfile
from pathlib import Path

import uvicorn

from adapters.roku import Roku
from backend.main import create
from backend.store import Store
from security.local import Network
from tests.simulator import simulator


class TestNetwork(Network):
    def target(self, ip):
        if ip != "127.0.0.1":
            raise ValueError
        return ip


if __name__ == "__main__":
    with simulator() as http, tempfile.TemporaryDirectory() as folder:
        Roku.port = http.server_port
        store = Store(Path(folder))
        store.account("qa", os.environ["TEST_PASSWORD"])
        app = create(store, TestNetwork(port=18765))
        # Test route must precede the static mount.
        static = app.routes.pop()

        @app.get("/api/received")
        def received():
            return http.calls

        app.routes.append(static)
        uvicorn.run(
            app, host="127.0.0.1", port=18765, proxy_headers=False, access_log=False
        )
