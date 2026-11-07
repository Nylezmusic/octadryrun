import { Suspense, useCallback, useEffect, useRef, useState } from "react";
import { Loader2 } from "lucide-react";
import { APPS, APP_BY_KEY } from "./appList";
import { Window } from "./Window";
import { Taskbar } from "./Taskbar";
import { StartMenu } from "./StartMenu";
import { Particles } from "./Particles";
import { LiveProvider } from "../../lib/live";
import { api } from "../../lib/api";

const useMobile = () => {
  const [m, setM] = useState(window.innerWidth < 768);
  useEffect(() => { const f = () => setM(window.innerWidth < 768); window.addEventListener("resize", f); return () => window.removeEventListener("resize", f); }, []);
  return m;
};

async function registerDevice() {
  let fp = localStorage.getItem("octa_device_fp");
  if (!fp) { fp = crypto.randomUUID(); localStorage.setItem("octa_device_fp", fp); }
  const ua = navigator.userAgent;
  const label = `${/Mobile/.test(ua) ? "Mobile" : "Desktop"} · ${/Edg/.test(ua) ? "Edge" : /Chrome/.test(ua) ? "Chrome" : /Firefox/.test(ua) ? "Firefox" : /Safari/.test(ua) ? "Safari" : "Browser"}`;
  try {
    const r = await api.post("/devices/register", { fingerprint: fp, label, user_agent: ua, platform: navigator.platform || "", screen: `${window.screen.width}x${window.screen.height}` });
    localStorage.setItem("octa_device", r.data.id);
  } catch (_) {}
}

export default function Desktop() {
  const mobile = useMobile();
  const [wins, setWins] = useState([]);
  const [focus, setFocus] = useState(null);
  const [start, setStart] = useState(false);
  const zRef = useRef(10);
  const winsRef = useRef([]);
  winsRef.current = wins;

  useEffect(() => { registerDevice(); }, []);

  const bring = useCallback((id) => {
    const z = ++zRef.current;
    setWins((ws) => ws.map((w) => (w.id === id ? { ...w, z, min: false } : w)));
    setFocus(id);
  }, []);

  const open = useCallback((key) => {
    const ws = winsRef.current;
    const ex = ws.find((w) => w.app === key);
    if (ex) return bring(ex.id);
    const [w, h] = APP_BY_KEY[key].size;
    const off = (ws.length % 6) * 28;
    const id = `${key}-${Date.now()}`;
    const win = { id, app: key, x: Math.max(16, Math.min(210 + off, window.innerWidth - w - 16)), y: Math.max(12, 36 + off), w: Math.min(w, window.innerWidth - 32), h: Math.min(h, window.innerHeight - 110), z: ++zRef.current, min: false, max: false };
    winsRef.current = [...ws, win];
    setWins((cur) => (cur.some((x) => x.app === key) ? cur : [...cur, win]));
    setFocus(id);
  }, [bring]);

  useEffect(() => { if (!mobile) open("marin"); }, []); // eslint-disable-line

  const patch = (id, p) => setWins((ws) => ws.map((w) => (w.id === id ? { ...w, ...p } : w)));
  const toggle = (id) => {
    const w = wins.find((x) => x.id === id);
    if (w.min || focus !== id) bring(id); else patch(id, { min: true });
  };

  return (
    <LiveProvider>
      <div className="wallpaper relative h-screen w-full overflow-hidden" data-testid="desktop-wallpaper">
        <div className="grid-overlay absolute inset-0" />
        <Particles />
        <div className="pointer-events-none absolute bottom-24 right-8 hidden text-right lg:block">
          <div className="font-display text-6xl font-extrabold tracking-tight text-white/[0.06]">OCTAVY PRISM</div>
          <div className="mono text-xs text-violet-300/20">OCTA HYBRID OS · experimental build 1.0</div>
        </div>
        <div className="absolute left-0 top-0 grid grid-cols-4 gap-1 p-3 sm:grid-flow-col sm:grid-cols-none sm:grid-rows-[repeat(7,88px)]" data-testid="desktop-icons">
          {APPS.map((a) => (
            <button key={a.key} onDoubleClick={() => open(a.key)} onClick={() => (mobile ? open(a.key) : null)} data-testid={`desktop-icon-${a.key}`}
              className="desk-icon flex w-[78px] flex-col items-center gap-1.5 rounded-xl p-2 text-center">
              <div className="flex h-11 w-11 items-center justify-center rounded-2xl border border-violet-400/25 bg-gradient-to-br from-violet-500/25 to-fuchsia-500/5 shadow-[0_8px_20px_-8px_rgba(139,92,246,.6)]">
                <a.icon size={20} className="text-violet-100" />
              </div>
              <span className="text-[11px] font-medium leading-tight text-violet-50 [text-shadow:0_1px_6px_#000]">{a.title}</span>
            </button>
          ))}
        </div>
        {wins.map((w) => {
          const app = APP_BY_KEY[w.app];
          const C = app.C;
          return (
            <Window key={w.id} win={w} app={app} mobile={mobile} focused={focus === w.id} onFocus={() => focus !== w.id && bring(w.id)}
              onClose={() => setWins((ws) => ws.filter((x) => x.id !== w.id))} onMin={() => patch(w.id, { min: true })} onMax={() => patch(w.id, { max: !w.max })} onChange={(p) => patch(w.id, p)}>
              <Suspense fallback={<div className="flex h-full items-center justify-center"><Loader2 className="animate-spin text-violet-400" /></div>}>
                <C openApp={open} />
              </Suspense>
            </Window>
          );
        })}
        <StartMenu open={start} onOpen={open} onClose={() => setStart(false)} />
        <Taskbar windows={wins} focusedId={focus} onStart={() => setStart((s) => !s)} onToggle={toggle} onOpen={open} />
      </div>
    </LiveProvider>
  );
}
