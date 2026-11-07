import { useEffect, useState } from "react";
import { Search, LogOut, Lock } from "lucide-react";
import { APPS } from "./appList";
import { useAuth } from "../../context/Auth";

export const StartMenu = ({ open, onOpen, onClose }) => {
  const { user, logout } = useAuth();
  const [q, setQ] = useState("");
  useEffect(() => { if (!open) setQ(""); }, [open]);
  if (!open) return null;
  const list = APPS.filter((a) => (a.title + a.component).toLowerCase().includes(q.toLowerCase()));
  return (
    <>
      <div className="fixed inset-0 z-[9998]" onClick={onClose} />
      <div className="glass fixed bottom-16 left-2 right-2 z-[9999] rounded-2xl p-4 shadow-2xl sm:left-3 sm:right-auto sm:w-[420px]" style={{ animation: "winIn .18s ease-out" }} data-testid="start-menu">
        <div className="relative mb-4">
          <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-violet-400/60" />
          <input autoFocus className="field pl-8" placeholder="Search apps & agents" value={q} onChange={(e) => setQ(e.target.value)} data-testid="start-menu-search"
            onKeyDown={(e) => { if (e.key === "Enter" && list[0]) { onOpen(list[0].key); onClose(); } }} />
        </div>
        <div className="label mb-2">Applications</div>
        <div className="grid max-h-[50vh] grid-cols-3 gap-1.5 overflow-y-auto scroll-thin sm:grid-cols-4">
          {list.map((a) => (
            <button key={a.key} className="desk-icon flex flex-col items-center gap-1.5 rounded-xl p-2.5 text-center" onClick={() => { onOpen(a.key); onClose(); }} data-testid={`start-menu-item-${a.key}`}>
              <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-violet-500/25 bg-violet-500/10"><a.icon size={18} className="text-violet-200" /></div>
              <span className="text-[11px] font-medium leading-tight text-violet-100">{a.title}</span>
            </button>
          ))}
        </div>
        <div className="mt-4 flex items-center justify-between border-t border-violet-500/15 pt-3">
          <div>
            <div className="text-sm font-semibold text-white" data-testid="start-menu-user">{user?.name}</div>
            <div className="mono text-[10px] text-violet-300/60">{user?.email} · {user?.role}</div>
          </div>
          <div className="flex gap-1.5">
            <button className="btn" onClick={logout} title="Lock" data-testid="start-menu-lock"><Lock size={13} /></button>
            <button className="btn btn-danger" onClick={logout} data-testid="start-menu-logout"><LogOut size={13} /> Sign out</button>
          </div>
        </div>
      </div>
    </>
  );
};
