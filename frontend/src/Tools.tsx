import { useState } from "react";
import { Mic, Play, Plus, Trash2, X } from "lucide-react";
import {
  api,
  labels,
  type State,
  type TV,
  type Profile,
  type Run,
  type Step,
} from "./api";
type Props = { state: State; tv: TV; run: Run };
function describe(s: State, a: Step) {
  const d = s.devices.find((t) => t.id === a.device);
  return (
    (a.delay ? "Tras " + a.delay + " s · " : "") +
    (a.device === "all" ? "Todas las compatibles" : d?.name || "TV eliminada") +
    " · " +
    labels[a.key] +
    " " +
    (a.key === "app" ? d?.apps[a.value] || "Aplicación no disponible" : a.value)
  );
}
export function Routines({
  state,
  tv,
  run,
  profile,
}: Props & { profile: (p: Partial<Profile>) => void }) {
  const [steps, update] = useState<Step[]>([]),
    [name, title] = useState(""),
    [daily, time] = useState(""),
    [minutes, delay] = useState(0);
  function step(d?: TV): Step {
    return {
      device: d?.id || "all",
      key: d?.keys[0] || "off",
      value: "",
      delay: 0,
    };
  }
  const shortcuts = state.profile.shortcuts;
  return (
    <div className="stack">
      <section>
        <h2>Nueva secuencia</h2>
        <p>
          Usa un nombre como «Modo cine» para activarla con el asistente. Hora
          del servidor · {state.clock}
        </p>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            run(async () => {
              await api("routines", { name, steps, daily, minutes });
              update([]);
              title("");
              time("");
              delay(0);
            }, "Rutina guardada");
          }}
        >
          <label>
            Nombre
            <input
              required
              maxLength={64}
              value={name}
              onChange={(e) => title(e.target.value)}
            />
          </label>
          {steps.map((a, i) => {
            const d = state.devices.find((t) => t.id === a.device);
            function patch(p: Partial<Step>) {
              update(steps.map((x, j) => (j === i ? { ...x, ...p } : x)));
            }
            return (
              <fieldset
                key={i}
                className="grid gap-3 p-3 border border-current/15 rounded-2xl min-w-0"
              >
                <div className="item">
                  Paso {i + 1}
                  <button
                    type="button"
                    aria-label="Quitar paso"
                    onClick={() => update(steps.filter((_, j) => j !== i))}
                  >
                    <X />
                  </button>
                </div>
                <label>
                  Televisión
                  <select
                    value={a.device}
                    onChange={(e) =>
                      patch(
                        step(
                          state.devices.find((t) => t.id === e.target.value),
                        ),
                      )
                    }
                  >
                    {state.devices.map((t) => (
                      <option key={t.id} value={t.id}>
                        {t.name}
                      </option>
                    ))}
                    <option value="all">Todas con apagado explícito</option>
                  </select>
                </label>
                <label>
                  Acción
                  <select
                    value={a.key}
                    onChange={(e) => patch({ key: e.target.value, value: "" })}
                  >
                    {(d?.keys || ["off"]).map((k) => (
                      <option key={k} value={k}>
                        {labels[k]}
                      </option>
                    ))}
                  </select>
                </label>
                {a.key === "app" && (
                  <label>
                    Aplicación
                    <select
                      required
                      value={a.value}
                      onChange={(e) => patch({ value: e.target.value })}
                    >
                      <option value="">Elegir</option>
                      {Object.entries(d?.apps || {}).map(([v, n]) => (
                        <option value={v} key={v}>
                          {n}
                        </option>
                      ))}
                    </select>
                  </label>
                )}
                {["text", "digit", "volume"].includes(a.key) && (
                  <label>
                    Valor
                    <input
                      required
                      maxLength={80}
                      value={a.value}
                      onChange={(e) => patch({ value: e.target.value })}
                    />
                  </label>
                )}
                <label>
                  Espera previa en segundos
                  <input
                    type="number"
                    min="0"
                    max="3600"
                    value={a.delay}
                    onChange={(e) => patch({ delay: +e.target.value })}
                  />
                </label>
              </fieldset>
            );
          })}
          <button
            type="button"
            disabled={steps.length >= 24}
            onClick={() => update([...steps, step(tv)])}
          >
            <Plus />
            Añadir paso
          </button>
          {steps.length === 1 &&
            steps[0].device !== "all" &&
            !steps[0].delay && (
              <button
                type="button"
                disabled={
                  !name.trim() ||
                  (["app", "text", "digit", "volume"].includes(steps[0].key) &&
                    !steps[0].value)
                }
                onClick={() =>
                  profile({ shortcuts: { ...shortcuts, [name]: steps[0] } })
                }
              >
                Guardar como atajo del mando
              </button>
            )}
          <div className="grid grid-cols-2 gap-3">
            <label>
              Cada día a las
              <input
                disabled={!!minutes}
                type="time"
                value={daily}
                onChange={(e) => time(e.target.value)}
              />
            </label>
            <label>
              O en minutos
              <input
                type="number"
                disabled={!!daily}
                min="0"
                max="10080"
                value={minutes}
                onChange={(e) => delay(+e.target.value)}
              />
            </label>
          </div>
          <button className="primary" disabled={!steps.length}>
            Guardar rutina
          </button>
        </form>
      </section>
      {Object.entries(shortcuts).map(([n, a]) => (
        <section className="item" key={n}>
          {n} · {describe(state, a)}
          <button
            aria-label="Borrar atajo"
            onClick={() =>
              profile({
                shortcuts: Object.fromEntries(
                  Object.entries(shortcuts).filter(([k]) => k !== n),
                ),
              })
            }
          >
            <Trash2 />
          </button>
        </section>
      ))}
      {state.routines.map((r) => (
        <section key={r.id}>
          <h2>
            {r.name} · {r.status}
          </h2>
          <p>
            {r.daily
              ? "Cada día · " + r.daily
              : r.next
                ? new Date(r.next * 1000).toLocaleString()
                : "Manual"}
          </p>
          {r.steps.map((a, i) => (
            <p key={i}>{describe(state, a)}</p>
          ))}
          <div className="row">
            <button
              disabled={r.running}
              onClick={() => run(() => api("routines/" + r.id, {}))}
            >
              <Play />
              Ejecutar
            </button>
            <button
              disabled={r.running}
              onClick={() =>
                run(() => api("routines/" + r.id, undefined, "DELETE"))
              }
            >
              <Trash2 />
              Borrar
            </button>
          </div>
        </section>
      ))}
    </div>
  );
}
async function record() {
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  try {
    const recorder = new MediaRecorder(stream);
    const chunks: Blob[] = [];
    recorder.ondataavailable = (e) => chunks.push(e.data);
    await new Promise<void>((ok, fail) => {
      recorder.onstop = () => ok();
      recorder.onerror = fail;
      recorder.start();
      setTimeout(() => {
        if (recorder.state === "recording") recorder.stop();
      }, 5000);
    });
    const ctx = new OfflineAudioContext(1, 80000, 16000);
    const source = ctx.createBufferSource();
    source.buffer = await ctx.decodeAudioData(
      await new Blob(chunks).arrayBuffer(),
    );
    source.connect(ctx.destination);
    source.start();
    const samples = (await ctx.startRendering()).getChannelData(0);
    const pcm = Int16Array.from(
      samples,
      (v) => Math.min(1, Math.max(-1, v)) * 32767,
    );
    return new Blob([pcm.buffer]);
  } finally {
    stream.getTracks().forEach((t) => t.stop());
  }
}
type Proposal = {
  step?: Step;
  minutes: number;
  routine?: string;
  name: string;
  steps?: Step[];
};
export function Assistant({ state, tv, run }: Props) {
  const [text, write] = useState(""),
    [busy, wait] = useState(false),
    [ollama, useModel] = useState(false),
    [p, preview] = useState<Proposal>();
  return (
    <section>
      <h2>Asistente local</h2>
      <p>Español · Català · English</p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          preview(undefined);
          run(async () =>
            preview(await api("interpret", { device: tv.id, text, ollama })),
          );
        }}
      >
        <label>
          Orden para {tv.name}
          <input
            placeholder="Apaga la televisión dentro de 30 minutos"
            maxLength={64}
            required
            value={text}
            onChange={(e) => {
              write(e.target.value);
              preview(undefined);
            }}
          />
        </label>
        {state.ollama && (
          <label className="check">
            <input
              type="checkbox"
              checked={ollama}
              onChange={(e) => useModel(e.target.checked)}
            />
            Interpretar con Ollama local
          </label>
        )}
        <div className="actions">
          <button
            type="button"
            disabled={
              !isSecureContext || !state.voice || busy || !window.MediaRecorder
            }
            onClick={() => {
              wait(true);
              preview(undefined);
              run(async () =>
                write((await api("voice", await record())).text),
              ).finally(() => wait(false));
            }}
          >
            <Mic />
            {busy ? "Escuchando…" : "Hablar · 5 s"}
          </button>
          <button disabled={busy} className="primary">
            Interpretar
          </button>
        </div>
        {(!state.voice || !isSecureContext) && (
          <small>
            Para dictar configura Vosk y accede mediante HTTPS o localhost.
          </small>
        )}
      </form>
      {p && (
        <div className="mt-5">
          <h2>Confirmar orden</h2>
          {p.step && (
            <p>
              {describe(state, p.step)}{" "}
              {p.minutes ? "en " + p.minutes + " min" : ""}
            </p>
          )}
          {p.steps?.map((a, i) => (
            <p key={i}>{describe(state, a)}</p>
          ))}
          <button
            onClick={() => {
              preview(undefined);
              run(
                () =>
                  p.routine
                    ? api("routines/" + p.routine, {})
                    : p.minutes
                      ? api("routines", {
                          name: text,
                          minutes: p.minutes,
                          steps: [p.step],
                        })
                      : api(
                          "devices/" + p.step!.device + "/command",
                          p.step && { key: p.step.key, value: p.step.value },
                        ),
                p.minutes ? "Temporizador guardado" : "Orden enviada",
              );
            }}
          >
            {p.minutes ? "Programar" : "Ejecutar"}
          </button>
        </div>
      )}
    </section>
  );
}
