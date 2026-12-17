export type TV = {
  id: string;
  name: string;
  room: string;
  mac: string;
  ip: string;
  maker: string;
  model: string;
  reported?: string;
  protocol: string;
  keys: string[];
  apps: Record<string, string>;
  online: boolean;
  ms: number | null;
  error: string;
  state: string;
};
export type Step = {
  device: string;
  key: string;
  value: string;
  delay: number;
};
export type Routine = {
  id: string;
  name: string;
  steps: Step[];
  daily: string;
  minutes: number;
  status: string;
  next: number;
  running: boolean;
};
export type Profile = {
  favorites: string[];
  last: string | null;
  shortcuts: Record<string, Step>;
};
export type State = {
  devices: TV[];
  user: string;
  network: string;
  profile: Profile;
  routines: Routine[];
  clock: string;
  voice: boolean;
  ollama: boolean;
};
export const protocols: Record<string, string> = {
  roku: "Roku · ECP",
  android: "Android / Google TV · Remote v2",
  sony: "Sony BRAVIA · PSK",
  webos: "LG webOS",
  samsung: "Samsung · Tizen",
  philips: "Philips · JointSPACE v1",
};
export const labels: Record<string, string> = {
  on: "Encender",
  off: "Apagar",
  power: "Alternar encendido",
  wake: "Wake-on-LAN",
  louder: "Subir volumen",
  quieter: "Bajar volumen",
  mute: "Silencio",
  channelup: "Canal siguiente",
  channeldown: "Canal anterior",
  up: "Arriba",
  down: "Abajo",
  left: "Izquierda",
  right: "Derecha",
  ok: "OK",
  home: "Inicio",
  source: "Entradas",
  back: "Atrás",
  settings: "Ajustes TV",
  info: "Información",
  play: "Reproducir",
  pause: "Pausa",
  toggleplay: "Reproducir o pausar",
  forward: "Avanzar",
  rewind: "Retroceder",
  replay: "Repetir",
  erase: "Borrar",
  digit: "Número",
  text: "Texto",
  volume: "Volumen %",
  app: "Abrir aplicación",
  hdmi1: "HDMI 1",
  hdmi2: "HDMI 2",
  hdmi3: "HDMI 3",
  hdmi4: "HDMI 4",
};
export async function api(
  path: string,
  body?: unknown,
  method = body === undefined ? "GET" : "POST",
) {
  const audio = body instanceof Blob;
  const r = await fetch("/api/" + path, {
    method,
    headers: {
      "X-Remote": "1",
      "Content-Type": audio ? "application/octet-stream" : "application/json",
    },
    body: audio ? body : JSON.stringify(body),
    signal: AbortSignal.timeout(55000),
  });
  if (r.status === 401) window.dispatchEvent(new Event("signedout"));
  const data = await r.json();
  if (!r.ok) throw Error(data.detail || "Error de comunicación");
  return data;
}
export type Run = (
  fn: () => Promise<unknown>,
  success?: string,
) => Promise<void>;
export type Send = (key: string, value?: string) => void;
