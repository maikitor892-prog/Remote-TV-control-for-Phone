import { useState } from "react";
import { Radar, Monitor, Plus, ChevronRight, Wifi, Trash2 } from "lucide-react";
import { protocols, api, labels, type TV, type Run, type State } from "./api";
type Candidate = {
  ip: string;
  name: string;
  protocol: string;
  model: string;
  maker: string;
};
export function Devices({
  state,
  run,
  choose,
  go,
}: {
  state: State;
  run: Run;
  choose: (id: string) => void;
  go: (page: string) => void;
}) {
  const [editing, edit] = useState<TV>(),
    [pair, setPair] = useState<Candidate>(),
    [replace, setReplace] = useState(""),
    [pin, setPin] = useState(false),
    [busy, setBusy] = useState(false);
  const [results, setResults] = useState<{
    found: Candidate[];
    failed: string[];
  }>();
  function start(c: Candidate, old?: TV) {
    setPair(c);
    setReplace(old?.id || "");
    setPin(false);
    edit(old);
  }
  if (pair || editing) {
    const protocol = pair?.protocol || "";
    return (
      <section>
        <h2>{pair ? "Vincular televisión" : "Editar dispositivo"}</h2>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            const fields = Object.fromEntries(new FormData(e.currentTarget));
            setBusy(true);
            run(async () => {
              if (pair) {
                const res = await api("pair", {
                  ...fields,
                  protocol,
                  consent: true,
                  replace: replace || null,
                });
                if (res.pin) {
                  setPin(true);
                  return;
                }
                choose(res.id);
                go("Mando");
              } else await api("devices/" + editing?.id, fields, "PUT");
              edit(undefined);
              setPair(undefined);
            }).finally(() => setBusy(false));
          }}
        >
          <label>
            Nombre
            <input
              name="name"
              required
              maxLength={64}
              defaultValue={editing?.name || pair?.name}
              placeholder="TV del salón"
            />
          </label>
          <label>
            Habitación
            <input
              name="room"
              maxLength={48}
              defaultValue={editing?.room}
              placeholder="Salón"
            />
          </label>
          {pair && (
            <>
              <label>
                Dirección IPv4
                <input
                  required
                  readOnly={pin}
                  name="ip"
                  defaultValue={pair.ip}
                />
              </label>
              <label>
                Sistema de la TV
                <select
                  required
                  disabled={pin}
                  value={protocol}
                  onChange={(e) =>
                    setPair({ ...pair, protocol: e.target.value })
                  }
                >
                  <option value="">Selecciona el protocolo</option>
                  {Object.entries(protocols).map(([v, n]) => (
                    <option key={v} value={v}>
                      {n}
                    </option>
                  ))}
                </select>
              </label>
              <p>
                {(
                  {
                    roku: "Activa el control por aplicaciones móviles. ECP no usa PIN.",
                    android:
                      "Compatible con Android TV Remote Service v2, también en Google TV y algunos equipos Xiaomi, Hisense, Sony y Philips.",
                    samsung:
                      "Acepta la solicitud de Universal Smart Remote en la pantalla.",
                    webos:
                      "Activa LG Connect Apps y autoriza el cliente webOS que aparece al vincular.",
                    sony: "Activa Control IP con clave previamente compartida. La TV recibe esa clave por HTTP.",
                    philips:
                      "Solo JointSPACE v1 sin autenticación. No funciona en v6.",
                  } as Record<string, string>
                )[protocol] ||
                  "Para Hisense y Xiaomi comprueba el sistema. VIDAA y Fire OS sin soporte directo."}
              </p>
              {(pin || protocol === "sony") && (
                <label>
                  {pin
                    ? "Código de seis caracteres de la TV"
                    : "PSK de la televisión"}
                  <input
                    type="password"
                    autoComplete="off"
                    name="secret"
                    required
                    maxLength={pin ? 6 : 128}
                  />
                </label>
              )}
            </>
          )}
          <label>
            MAC para Wake-on-LAN (opcional)
            <input
              name="mac"
              defaultValue={editing?.mac}
              placeholder="Seis pares separados por dos puntos"
            />
          </label>
          {pair && (
            <label className="check">
              <input type="checkbox" required />
              Tengo permiso para controlar esta TV en {state.network}.
            </label>
          )}
          <button className="primary" disabled={busy}>
            {busy
              ? "Esperando al televisor…"
              : pair
                ? protocol === "android" && !pin
                  ? "Solicitar código"
                  : "Vincular"
                : "Guardar"}
          </button>
          {!pair && editing && (
            <>
              <button type="button" onClick={() => start(editing, editing)}>
                Cambiar IP o volver a vincular
              </button>
              <button
                type="button"
                className="red"
                onClick={() =>
                  confirm("¿Olvidar la televisión?") &&
                  run(async () => {
                    await api("devices/" + editing.id, undefined, "DELETE");
                    edit(undefined);
                  })
                }
              >
                <Trash2 />
                Olvidar
              </button>
            </>
          )}
          <button
            type="button"
            disabled={busy}
            onClick={() => {
              edit(undefined);
              setPair(undefined);
            }}
          >
            Cancelar
          </button>
        </form>
      </section>
    );
  }
  return (
    <div className="stack">
      {state.devices.length > 0 && (
        <section>
          <h2>Mis televisiones</h2>
          {state.devices.map((d) => (
            <div className="item" key={d.id}>
              <button
                onClick={() => {
                  choose(d.id);
                  go("Mando");
                }}
              >
                <Monitor />
                {d.room} · {d.name}
              </button>
              <button onClick={() => edit(d)}>Editar</button>
            </div>
          ))}
        </section>
      )}
      <section>
        <Radar className="hero" />
        <h2>
          {state.devices.length ? "Añadir otra TV" : "Conecta tu primera TV"}
        </h2>
        <p>
          Enciende la televisión y conecta ambos equipos a la misma red. Al
          buscar autorizas el descubrimiento local por SSDP y mDNS en{" "}
          {state.network}.
        </p>
        <div className="actions">
          <button
            className="primary"
            disabled={busy}
            onClick={() => {
              setBusy(true);
              run(async () => setResults(await api("discover", {}))).finally(
                () => setBusy(false),
              );
            }}
          >
            <Wifi />
            {busy ? "Buscando…" : "Buscar en mi red"}
          </button>
          <button
            onClick={() =>
              start({ ip: "", name: "", protocol: "", model: "", maker: "" })
            }
          >
            <Plus />
            Añadir por IP
          </button>
        </div>
        {results?.failed.length ? (
          <p>Sin acceso a {results.failed.join(", ")}. Prueba por IP.</p>
        ) : null}
        {results && !results.found.length && (
          <p>
            No se detectaron equipos. Revisa el aislamiento Wi-Fi o añade la IP
            manualmente.
          </p>
        )}
        {results?.found.map((c) => (
          <button className="w-full mt-3" key={c.ip} onClick={() => start(c)}>
            {c.name} · {c.model} · {c.ip}
            <ChevronRight />
          </button>
        ))}
      </section>
    </div>
  );
}
export function Diagnostics({ state, run }: { state: State; run: Run }) {
  return (
    <div className="stack">
      <section>
        <h2>Servidor local conectado</h2>
        <p>
          {state.network} · {state.clock} · {state.routines.length} rutinas
        </p>
        {state.routines.map((r) => (
          <p key={r.id}>
            {r.name} · {r.status}
          </p>
        ))}
      </section>
      {state.devices.map((d) => (
        <section key={d.id}>
          <h2>
            {d.name} · {d.online ? "En línea" : "Sin conexión"}
          </h2>
          <p>
            {d.reported} {d.maker} {d.model}
          </p>
          <p>
            {d.ip} · {protocols[d.protocol]} · {d.ms ?? "—"} ms
          </p>
          <p>Vínculo guardado · {d.state || "Estado de energía desconocido"}</p>
          {d.error && <p className="error">{d.error}</p>}
          <p>{d.keys.map((k) => labels[k]).join(" · ")}</p>
          <button
            onClick={() =>
              run(
                () => api("devices/" + d.id + "/probe", {}),
                "Estado actualizado",
              )
            }
          >
            Actualizar estado y aplicaciones
          </button>
        </section>
      ))}
    </div>
  );
}
