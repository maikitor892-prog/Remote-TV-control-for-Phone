import secrets

from backend import __main__ as cli
from backend.store import Store


def test_local_start(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("REMOTE_HOST", "127.0.0.1")
    monkeypatch.setattr(cli, "interfaces", lambda: [])
    monkeypatch.setattr(cli.os, "umask", lambda mask: None)
    for k in ("TLS_CERT", "TLS_KEY", "REMOTE_PORT"):
        monkeypatch.delenv(k, raising=False)
    db = Store(tmp_path / ".data")
    db.account("tester", secrets.token_urlsafe(24))
    db.db.close()

    def run(app, **kw):
        assert kw["host"] == "127.0.0.1"
        assert not kw["proxy_headers"]
        app.state.hub.store.db.close()

    monkeypatch.setattr(cli.uvicorn, "run", run)
    cli.main()
    assert "http://127.0.0.1:8765" in capsys.readouterr().out
