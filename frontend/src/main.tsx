import { useEffect, useState, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  Radio,
  LayoutGrid,
  AudioLines,
  MonitorSmartphone,
  SlidersHorizontal,
  Activity,
  Zap,
  LogOut,
  Sun,
  Moon,
  Gamepad2,
  ChevronDown,
  Power,
  Star,
} from "lucide-react";
import { api, type State, type Profile, type Run } from "./api";
import { Remote, Apps, Packages } from "./Remote";
import { Devices, Diagnostics } from "./Devices";
import { Routines, Assistant } from "./Tools";
import "./style.css";

const pages = [
  "Mando",
  "Apps",
  "Asistente",
  "Rutinas",
  "Dispositivos",
  "Diagnóstico",
  "Ajustes",
];
const icons = [
  Gamepad2,
  LayoutGrid,
  AudioLines,
  Zap,
  MonitorSmartphone,
  Activity,
  SlidersHorizontal,
];
function Brand() {
  return (
    <div className="brand">
      <Radio />
      <span>
        Universal <b>Smart Remote</b>
      </span>
    </div>
  );
}
function App() {
  const [s, set] = useState<State>(),
    [page, go] = useState("Mando"),
    [id, pick] = useState(""),
    [connected, link] = useState(true),
    [msg, show] = useState(""),
    [ready, init] = useState(false);
  const [light, theme] = useState(localStorage.theme === "light");
  const timeout = useRef(0);
  function notice(t: string) {
    show(t);
    clearTimeout(timeout.current);
    timeout.current = window.setTimeout(() => show(""), 4500);
  }
  const auth = !!s;
  async function refresh() {
    try {
      const data: State = await api("state");
      set(data);
      link(true);
    } catch (e) {
      if (e instanceof TypeError || e instanceof DOMException) link(false);
    } finally {
      init(true);
    }
  }
  useEffect(() => {
    const out = () => {
      set(undefined);
      pick("");
      go("Mando");
    };
    window.addEventListener("signedout", out);
    refresh();
    const timer = setInterval(() => {
      if (!connected || auth) refresh();
    }, 20000);
    return () => {
      clearInterval(timer);
      window.removeEventListener("signedout", out);
    };
  }, [auth, connected]);
  useEffect(() => {
    if (!auth) return;
    let done = false,
      ws: WebSocket,
      t: number;
    function connect() {
      ws = new WebSocket(
        (location.protocol === "https:" ? "wss://" : "ws://") +
          location.host +
          "/events",
      );
      ws.onmessage = (e) => {
        if (e.data === "refresh") {
          ws.send("ack");
          refresh();
        }
      };
      ws.onclose = () => {
        if (!done) {
          refresh();
          t = window.setTimeout(connect, 4000);
        }
      };
    }
    connect();
    return () => {
      done = true;
      clearTimeout(t);
      ws.close();
    };
  }, [auth]);
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [page]);
  const run: Run = async (fn, success) => {
    try {
      await fn();
      if (success) notice(success);
      await refresh();
    } catch (e) {
      if (e instanceof TypeError) link(false);
      notice(e instanceof Error ? e.message : "No se pudo completar");
    }
  };
  const tv =
    s?.devices.find((d) => d.id === (id || s.profile.last)) || s?.devices[0];
  const profile = (patch: Partial<Profile>) =>
    run(() => api("profile", { ...s?.profile, ...patch }, "PUT"));
  function choose(uid: string) {
    pick(uid);
    profile({ last: uid });
  }
  function send(key: string, value = "", uid = tv?.id) {
    if (!connected || !uid) return notice("Conecta el servidor local");
    navigator.vibrate?.(12);
    run(
      async () => {
        const r = await api("devices/" + uid + "/command", { key, value });
        if (uid === "all")
          notice(r.sent + " órdenes enviadas · " + r.skipped + " omitidas");
      },
      key === "app" ? "Orden de apertura enviada" : undefined,
    );
  }
  function toggle(f: string) {
    if (s) {
      const a = s.profile.favorites;
      profile({
        favorites: a.includes(f) ? a.filter((x) => x !== f) : [f, ...a],
      });
    }
  }
  const current =
    !tv && !["Diagnóstico", "Ajustes"].includes(page) ? "Dispositivos" : page;
  const toast = (
    <>
      {!connected && (
        <div className="offline">
          Servidor sin conexión. Para enviar órdenes necesitas el servidor local
          y la TV. <button onClick={refresh}>Reintentar</button>
        </div>
      )}
      {msg && (
        <div role="status" onClick={() => show("")} className="toast">
          {msg}
        </div>
      )}
    </>
  );
  if (!s)
    return (
      <main className="login">
        {toast}
        <section>
          <Brand />
          <h1>Tu mando, en casa.</h1>
          <p>Accede con la cuenta creada en el servidor local.</p>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const data = Object.fromEntries(new FormData(e.currentTarget));
              run(() => api("login", data));
            }}
          >
            <label>
              Usuario
              <input autoComplete="username" name="name" required />
            </label>
            <label>
              Contraseña
              <input
                autoComplete="current-password"
                type="password"
                name="password"
                required
              />
            </label>
            <button className="primary" disabled={!ready || !connected}>
              Entrar
            </button>
          </form>
          {!isSecureContext && (
            <small>
              HTTP sin cifrar. Usa solo una red de confianza o activa HTTPS.
            </small>
          )}
        </section>
      </main>
    );
  const apps = tv && { tv, send, toggle, favorites: s.profile.favorites };
  const props = { state: s, run, go, choose };
  const all = () => {
    if (confirm("¿Apagar todas las TV con apagado explícito?"))
      send("off", "", "all");
  };
  return (
    <div className={light ? "shell light" : "shell"}>
      {toast}
      <aside>
        <Brand />
        <nav>
          {pages.map((p, i) => {
            const Icon = icons[i];
            return (
              <button
                key={p}
                aria-label={p}
                title={p}
                aria-pressed={p === current}
                onClick={() => go(p)}
              >
                <Icon />
                {p}
              </button>
            );
          })}
        </nav>
        <small>Red doméstica · {s.user}</small>
      </aside>
      <main>
        <header>
          <div>
            <small>UNIVERSAL SMART REMOTE</small>
            <h1>{current}</h1>
          </div>
          {tv && (
            <div className="select">
              <span className={tv.online && connected ? "dot live" : "dot"} />
              <select
                aria-label="Televisión"
                value={tv.id}
                onChange={(e) => choose(e.target.value)}
              >
                {s.devices.map((d) => (
                  <option key={d.id} value={d.id}>
                    {s.profile.favorites.includes(d.id) ? "★ " : ""}
                    {d.name} {d.room && " · " + d.room}
                  </option>
                ))}
              </select>
              <ChevronDown size={16} />
            </div>
          )}
        </header>
        {!connected ? (
          <section>
            Sin conexión con el servidor. No se guardarán órdenes pendientes.
          </section>
        ) : (
          <>
            {current === "Dispositivos" && <Devices {...props} />}
            {current === "Diagnóstico" && <Diagnostics state={s} run={run} />}
            {current === "Ajustes" && (
              <section>
                <h2>Preferencias de {s.user}</h2>
                <div className="stack">
                  <button
                    onClick={() => {
                      localStorage.theme = light ? "dark" : "light";
                      theme(!light);
                    }}
                  >
                    {light ? <Moon /> : <Sun />}Modo{" "}
                    {light ? "oscuro" : "claro"}
                  </button>
                  <button onClick={() => run(() => api("logout", {}))}>
                    <LogOut />
                    Cerrar sesión
                  </button>
                </div>
                <h2 className="mt-6">Instalación</h2>
                <p>
                  {isSecureContext
                    ? "Usa «Instalar» o «Añadir a pantalla de inicio» en tu navegador."
                    : "Configura HTTPS para instalar la PWA y usar el micrófono."}
                </p>
                <p>
                  Teclado físico · flechas, Intro, Esc, Inicio, +, −, M, espacio
                  y números cuando el foco está fuera de los controles.
                </p>
              </section>
            )}
            {tv && apps && (
              <>
                {current === "Mando" && (
                  <div className="desk">
                    <Remote key={tv.id} tv={tv} send={send} />
                    <div className="stack">
                      <section>
                        <div className="item">
                          <h2>{tv.name}</h2>
                          <button
                            aria-label="TV favorita"
                            aria-pressed={s.profile.favorites.includes(tv.id)}
                            onClick={() => toggle(tv.id)}
                          >
                            <Star />
                          </button>
                        </div>
                        <p>
                          {tv.online ? "En línea" : "Sin conexión"} · {tv.maker}{" "}
                          {tv.model} {tv.state}
                        </p>
                        {tv.error && <p className="error">{tv.error}</p>}
                      </section>
                      {Object.keys(s.profile.shortcuts).length > 0 && (
                        <section>
                          <h2>Mis atajos</h2>
                          <div className="actions">
                            {Object.entries(s.profile.shortcuts).map(
                              ([name, a]) => (
                                <button
                                  key={name}
                                  onClick={() => send(a.key, a.value, a.device)}
                                >
                                  <Zap />
                                  {name}
                                </button>
                              ),
                            )}
                          </div>
                        </section>
                      )}
                      <Apps {...apps} compact />
                      <button
                        className="red"
                        disabled={
                          !s.devices.some((d) => d.keys.includes("off"))
                        }
                        onClick={all}
                      >
                        <Power />
                        Apagar todas
                      </button>
                    </div>
                  </div>
                )}
                {current === "Apps" && (
                  <div className="stack">
                    <Apps {...apps} />
                    {tv.protocol === "android" && (
                      <Packages
                        tv={tv}
                        save={(apps) =>
                          run(() =>
                            api(
                              "devices/" + tv.id + "/packages",
                              { apps },
                              "PUT",
                            ),
                          )
                        }
                      />
                    )}
                  </div>
                )}
                {current === "Rutinas" && (
                  <Routines state={s} tv={tv} run={run} profile={profile} />
                )}
                {current === "Asistente" && (
                  <Assistant key={tv.id} state={s} tv={tv} run={run} />
                )}
              </>
            )}
          </>
        )}
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
if ("serviceWorker" in navigator)
  navigator.serviceWorker.register("/sw.js").catch(() => {});
