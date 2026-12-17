import { useEffect, useRef, useState, type ReactNode } from "react";
import {
  Power,
  ChevronUp,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  VolumeX,
  House,
  CornerUpLeft,
  Settings2,
  Plus,
  Minus,
  Play,
  Pause,
  FastForward,
  Rewind,
  Keyboard,
  Grid3x3,
  Touchpad,
  Info,
  LogIn,
  PlayCircle,
  Star,
  RotateCcw,
  Delete,
  ArrowUpRight,
} from "lucide-react";
import { labels, type TV, type Send } from "./api";
export function Apps({
  tv,
  send,
  favorites,
  toggle,
  compact = false,
}: {
  tv: TV;
  send: Send;
  favorites: string[];
  toggle: (id: string) => void;
  compact?: boolean;
}) {
  const fav = (id: string) => favorites.includes(tv.id + "/" + id);
  const list = Object.entries(tv.apps).sort(
    ([a], [b]) => Number(fav(b)) - Number(fav(a)),
  );
  return (
    <section>
      <h2>
        {compact
          ? "Acceso rápido"
          : tv.protocol === "android"
            ? "Aplicaciones configuradas"
            : "Aplicaciones instaladas"}
      </h2>
      {!list.length && tv.protocol !== "android" && (
        <p>
          La TV no ha facilitado un catálogo. Comprueba los permisos y actualiza
          desde Diagnóstico.
        </p>
      )}
      <div className="apps">
        {list.slice(0, compact ? 6 : undefined).map(([id, name]) => (
          <div key={id} className="appRow">
            <button
              disabled={!tv.keys.includes("app")}
              onClick={() => send("app", id)}
            >
              <i
                aria-hidden="true"
                style={{
                  background:
                    "hsl(" +
                    ((name.charCodeAt(0) * 31 + name.length * 13) % 360) +
                    " 45% 38%)",
                }}
              >
                {name.slice(0, 1)}
              </i>
              <span>{name}</span>
              <ArrowUpRight size={16} />
            </button>
            <button
              aria-label={"Favorito " + name}
              aria-pressed={fav(id)}
              onClick={() => toggle(tv.id + "/" + id)}
            >
              <Star size={17} fill={fav(id) ? "currentColor" : "none"} />
            </button>
          </div>
        ))}
      </div>
    </section>
  );
}
export function Remote({ tv, send }: { tv: TV; send: Send }) {
  const [mode, setMode] = useState(0),
    [text, setText] = useState(""),
    [volume, setVolume] = useState(20);
  const start = useRef([0, 0]);
  const has = (k: string) => tv.keys.includes(k);
  const btn = (k: string, el: ReactNode, v = "", cls = "") => (
    <button
      key={k + v}
      className={cls}
      disabled={!has(k)}
      aria-label={labels[k] + v}
      title={has(k) ? labels[k] : "No compatible · " + labels[k]}
      onClick={() => send(k, v)}
    >
      {el}
    </button>
  );
  useEffect(() => {
    const keys: Record<string, string> = {
      ArrowUp: "up",
      ArrowDown: "down",
      ArrowLeft: "left",
      ArrowRight: "right",
      Enter: "ok",
      Escape: "back",
      Home: "home",
      "+": "louder",
      "-": "quieter",
      " ": has("toggleplay") ? "toggleplay" : "play",
      m: "mute",
    };
    function press(e: KeyboardEvent) {
      if (
        e.ctrlKey ||
        e.altKey ||
        e.metaKey ||
        (e.target as HTMLElement).closest(
          "input,button,select,textarea,[contenteditable]",
        )
      )
        return;
      const digit = /^\d$/.test(e.key),
        k = digit ? "digit" : keys[e.key];
      if (k && has(k)) {
        e.preventDefault();
        send(k, digit ? e.key : "");
      }
    }
    window.addEventListener("keydown", press);
    return () => window.removeEventListener("keydown", press);
  });
  return (
    <section className="remote">
      <div className="row">
        {btn("source", <LogIn />)}
        {btn("info", <Info />)}
        {has("wake") && btn("wake", "WoL")}
        {has("power") ? (
          btn("power", <Power />, "", "red")
        ) : (
          <>
            {btn("on", "ON")}
            {btn("off", <Power />, "", "red")}
          </>
        )}
      </div>
      <div className="modes">
        {[<Grid3x3 />, <Touchpad />, <Keyboard />].map((icon, i) => (
          <button
            key={i}
            aria-pressed={mode === [3, 1, 2][i]}
            disabled={
              i === 0 ? !has("digit") : i === 1 ? !has("up") : !has("text")
            }
            onClick={() => setMode(mode === [3, 1, 2][i] ? 0 : [3, 1, 2][i])}
          >
            {icon}
            {["123", "Táctil", "Texto"][i]}
          </button>
        ))}
      </div>
      <div className="center">
        {mode === 0 ? (
          <div className="pad">
            {btn("up", <ChevronUp />, "", "north")}
            {btn("left", <ChevronLeft />, "", "west")}
            {btn("ok", "OK", "", "ok")}
            {btn("right", <ChevronRight />, "", "east")}
            {btn("down", <ChevronDown />, "", "south")}
          </div>
        ) : mode === 1 ? (
          <button
            className="touch"
            onPointerDown={(e) => {
              e.currentTarget.setPointerCapture(e.pointerId);
              start.current = [e.clientX, e.clientY];
            }}
            onPointerUp={(e) => {
              const x = e.clientX - start.current[0],
                y = e.clientY - start.current[1];
              const k =
                Math.hypot(x, y) < 20
                  ? "ok"
                  : Math.abs(x) > Math.abs(y)
                    ? x > 0
                      ? "right"
                      : "left"
                    : y > 0
                      ? "down"
                      : "up";
              if (has(k)) send(k);
            }}
          >
            Desliza para navegar
            <br />
            Toca para aceptar
          </button>
        ) : mode === 2 ? (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              send("text", text);
              setText("");
            }}
          >
            <label>
              Escribe en el campo activo de la TV
              <input
                autoFocus
                maxLength={80}
                required
                value={text}
                onChange={(e) => setText(e.target.value)}
              />
            </label>
            <div className="row">
              {btnErase()}
              <button className="primary">Enviar</button>
            </div>
          </form>
        ) : (
          <div className="digits">
            {"1234567890".split("").map((v) => btn("digit", v, v))}
          </div>
        )}
      </div>
      <div className="row">
        {btn("back", <CornerUpLeft />)}
        {btn("home", <House />)}
        {btn("settings", <Settings2 />)}
      </div>
      <div className="rockers">
        <div>
          {btn("louder", <Plus />)}
          <small>VOL</small>
          {btn("quieter", <Minus />)}
        </div>
        <div>
          {btn("mute", <VolumeX />)}
          {btn("replay", <RotateCcw />)}
        </div>
        <div>
          {btn("channelup", <ChevronUp />)}
          <small>CH</small>
          {btn("channeldown", <ChevronDown />)}
        </div>
      </div>
      <div className="row">
        {btn("rewind", <Rewind />)}
        {has("toggleplay") ? (
          btn("toggleplay", <PlayCircle />)
        ) : (
          <>
            {btn("play", <Play />)}
            {btn("pause", <Pause />)}
          </>
        )}
        {btn("forward", <FastForward />)}
      </div>
      {has("volume") && (
        <div className="row">
          <input
            aria-label="Volumen objetivo"
            type="range"
            min="0"
            max="100"
            value={volume}
            onChange={(e) => setVolume(+e.target.value)}
          />
          {btn("volume", volume + "%", String(volume))}
        </div>
      )}
      {tv.keys.some((k) => k.startsWith("hdmi")) && (
        <div className="row">
          {[1, 2, 3, 4].map((n) => btn("hdmi" + n, "HDMI " + n))}
        </div>
      )}
    </section>
  );
  function btnErase() {
    return (
      <button
        type="button"
        aria-label="Borrar"
        disabled={!has("erase")}
        onClick={() => send("erase")}
      >
        <Delete />
      </button>
    );
  }
}
export function Packages({
  tv,
  save,
}: {
  tv: TV;
  save: (apps: TV["apps"]) => void;
}) {
  return (
    <section>
      <h2>Paquetes Android TV</h2>
      <p>
        Remote v2 no enumera aplicaciones. Añade el nombre y el identificador de
        un paquete que hayas comprobado en la TV. El firmware decide si permite
        abrirlo.
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          const f = new FormData(e.currentTarget);
          save({
            ...tv.apps,
            [String(f.get("package"))]: String(f.get("name")),
          });
        }}
      >
        <label>
          Nombre
          <input name="name" required maxLength={64} />
        </label>
        <label>
          Identificador de paquete
          <input
            name="package"
            required
            maxLength={180}
            placeholder="Formato de dominio inverso"
          />
        </label>
        <button className="primary">Guardar paquete</button>
      </form>
      {Object.entries(tv.apps).map(([id, n]) => (
        <div key={id} className="item mt-3">
          {n}
          <button
            onClick={() =>
              save(
                Object.fromEntries(
                  Object.entries(tv.apps).filter(([k]) => k !== id),
                ),
              )
            }
          >
            Quitar
          </button>
        </div>
      ))}
    </section>
  );
}
