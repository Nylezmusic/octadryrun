import { useEffect, useState } from "react";
import { Wifi, WifiOff, ShieldAlert } from "lucide-react";
import { APP_BY_KEY } from "./appList";
import { useLiveStatus, useApi } from "../../lib/live";

const Clock = () => {
  const [t, setT] = useState(new Date());
  useEffect(() => { const i = setInterval(() => setT(new Date()), 15000); return () => clearInterval(i); }, []);
  return (
    <div className="text-right leading-tight" data-testid="taskbar-clock">
      <div className="text-[12px] font-semibold text-violet-100">{t.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</div>
      <div className="mono text-[9.5px] text-violet-300/60">{t.toLocaleDateString()}</div>
    </div>
  );
};

export const Taskbar = ({ windows, focusedId, onStart, onToggle, onOpen }) => {
  const live = useLiveStatus();
  const { data: pend } = useApi("/tasks?status=awaiting_approval&limit=50", ["task"]);
  const { data: running } = useApi("/tasks?status=running,pending_conflict,queued,waiting_dependency&limit=100", ["task"]);
  return (
    <div className="fixed bottom-0 left-0 right-0 z-[9000] flex h-14 items-center gap-2 border-t border-violet-500/20 bg-[#0b0418]/80 px-2 backdrop-blur-2xl sm:px-3" data-testid="taskbar">
      <button onClick={onStart} className="flex h-10 items-center gap-2 rounded-xl px-2.5 hover:bg-violet-500/15" data-testid="start-menu-button">
        <div className="prism-logo h-6 w-6" />
        <span className="font-display hidden text-sm font-bold tracking-wider text-white sm:inline">PRISM</span>
      </button>
      <div className="h-6 w-px bg-violet-500/20" />
      <div className="flex min-w-0 flex-1 items-center gap-1 overflow-x-auto scroll-thin">
        {windows.map((w) => {
          const app = APP_BY_KEY[w.app];
          const active = w.id === focusedId && !w.min;
          return (
            <button key={w.id} onClick={() => onToggle(w.id)} data-testid={`taskbar-app-${w.app}`}
              className={`relative flex h-10 shrink-0 items-center gap-2 rounded-lg px-3 text-xs font-medium transition-colors ${active ? "bg-violet-500/20 text-white" : "text-violet-200/70 hover:bg-violet-500/10"}`}>
              <app.icon size={15} />
              <span className="hidden md:inline">{app.title}</span>
              <span className={`absolute bottom-0.5 left-1/2 h-0.5 -translate-x-1/2 rounded-full bg-violet-400 transition-all ${active ? "w-5" : w.min ? "w-1.5 opacity-50" : "w-2.5"}`} />
            </button>
          );
        })}
      </div>
      <div className="flex items-center gap-2 sm:gap-3">
        {pend?.length > 0 && (
          <button onClick={() => onOpen("security")} className="flex items-center gap-1 rounded-lg bg-amber-500/15 px-2 py-1 text-[11px] font-semibold text-amber-300" data-testid="taskbar-approvals-badge">
            <ShieldAlert size={13} /> {pend.length}
          </button>
        )}
        <button onClick={() => onOpen("orchestra")} className="mono hidden rounded-lg px-2 py-1 text-[10.5px] text-violet-300/80 hover:bg-violet-500/10 sm:block" data-testid="taskbar-active-tasks">
          {running?.length ?? 0} active
        </button>
        <span title={live ? "Live channel connected" : "Live channel offline"} data-testid="taskbar-live-status">
          {live ? <Wifi size={15} className="text-emerald-400" /> : <WifiOff size={15} className="text-rose-400" />}
        </span>
        <Clock />
      </div>
    </div>
  );
};
