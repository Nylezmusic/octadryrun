import { useState } from "react";
import { ChevronDown, ChevronRight, Check, X, Ban, RotateCcw, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg, timeAgo } from "../../lib/api";

const STATUS = {
  operational: "bg-emerald-500/10 text-emerald-300 border-emerald-500/30",
  completed: "bg-emerald-500/10 text-emerald-300 border-emerald-500/30",
  passed: "bg-emerald-500/10 text-emerald-300 border-emerald-500/30",
  done: "bg-emerald-500/10 text-emerald-300 border-emerald-500/30",
  allowed: "bg-emerald-500/10 text-emerald-300 border-emerald-500/30",
  approved: "bg-emerald-500/10 text-emerald-300 border-emerald-500/30",
  recorded: "bg-emerald-500/10 text-emerald-300 border-emerald-500/30",
  reported: "bg-emerald-500/10 text-emerald-300 border-emerald-500/30",
  execution: "bg-emerald-500/10 text-emerald-300 border-emerald-500/30",
  running: "bg-cyan-500/10 text-cyan-300 border-cyan-500/30",
  queued: "bg-sky-500/10 text-sky-300 border-sky-500/30",
  partial: "bg-amber-500/10 text-amber-300 border-amber-500/30",
  pending_conflict: "bg-amber-500/10 text-amber-300 border-amber-500/30",
  pending: "bg-amber-500/10 text-amber-300 border-amber-500/30",
  waiting_dependency: "bg-amber-500/10 text-amber-300 border-amber-500/30",
  waiting: "bg-amber-500/10 text-amber-300 border-amber-500/30",
  awaiting_approval: "bg-orange-500/10 text-orange-300 border-orange-500/40",
  experimental: "bg-cyan-500/10 text-cyan-300 border-cyan-500/30",
  planned: "bg-purple-500/10 text-purple-300 border-purple-500/30",
  unavailable: "bg-purple-500/10 text-purple-300 border-purple-500/30",
  not_executed: "bg-amber-500/10 text-amber-300 border-amber-500/30",
  failed: "bg-rose-500/10 text-rose-300 border-rose-500/30",
  denied: "bg-rose-500/10 text-rose-300 border-rose-500/30",
  rejected: "bg-rose-500/10 text-rose-300 border-rose-500/30",
  blocked: "bg-rose-500/10 text-rose-300 border-rose-500/30",
  cancelled: "bg-zinc-500/10 text-zinc-300 border-zinc-500/30",
};

export const Badge = ({ s, children, testid }) => (
  <span data-testid={testid} className={`mono inline-flex items-center gap-1 rounded-md border px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider ${STATUS[s] || "border-violet-500/30 bg-violet-500/10 text-violet-300"}`}>
    {s === "running" && <span className="pulse-dot h-1.5 w-1.5 rounded-full bg-cyan-300" />}
    {children || String(s).replace(/_/g, " ")}
  </span>
);

export const Empty = ({ children }) => <div className="flex flex-col items-center justify-center py-12 text-center text-sm text-violet-300/50">{children}</div>;
export const Spin = () => <div className="flex justify-center py-10"><Loader2 className="animate-spin text-violet-400" /></div>;

export const Tabs = ({ tabs, value, onChange }) => (
  <div className="flex shrink-0 gap-1 overflow-x-auto border-b border-violet-500/15 px-3">
    {tabs.map(([k, label]) => <button key={k} className={`tab ${value === k ? "tab-active" : ""}`} onClick={() => onChange(k)} data-testid={`tab-${k}`}>{label}</button>)}
  </div>
);

export const Pane = ({ children, className = "" }) => <div className={`h-full overflow-y-auto p-4 scroll-thin ${className}`}>{children}</div>;

const ACTIONS = {
  awaiting_approval: [["approve", "Approve", Check, "btn-ok"], ["reject", "Reject", X, "btn-danger"]],
  queued: [["cancel", "Cancel", Ban, ""]],
  pending_conflict: [["cancel", "Cancel", Ban, ""]],
  waiting_dependency: [["cancel", "Cancel", Ban, ""]],
  running: [["cancel", "Stop", Ban, "btn-danger"]],
  failed: [["retry", "Retry", RotateCcw, ""]],
  cancelled: [["retry", "Retry", RotateCcw, ""]],
  blocked: [["retry", "Retry", RotateCcw, ""], ["cancel", "Cancel", Ban, ""]],
};

const Validation = ({ v }) => (
  <div className="mt-2 space-y-1">
    <div className="label">Validation (real checks)</div>
    {v.syntax.map((c) => (
      <div key={c.path} className="mono flex flex-wrap items-center gap-2 text-[11px] text-violet-200/80">
        <Badge s={c.status === "not_checked" ? "unavailable" : c.status} /> {c.path} <span className="text-violet-400/50">{c.check}</span>
        {c.status === "failed" && <span className="text-rose-300">{c.detail}</span>}
      </div>
    ))}
    <div className="mt-1.5 text-[11px] text-violet-200/80"><Badge s={v.execution.status} /> <span className="ml-1">Runtime tests</span></div>
    <pre className="mono max-h-40 overflow-auto whitespace-pre-wrap rounded-lg bg-black/40 p-2 text-[10.5px] text-violet-200/70 scroll-thin">{v.execution.detail}</pre>
  </div>
);

export const TaskRow = ({ t, onOpenApp }) => {
  const [open, setOpen] = useState(false);
  const act = async (a) => {
    try { await api.post(`/tasks/${t.id}/${a}`); toast.success(`Task ${a} sent`); } catch (e) { toast.error(errMsg(e)); }
  };
  return (
    <div className="card mb-2 p-3" data-testid={`task-row-${t.id}`}>
      <div className="flex flex-wrap items-center gap-2">
        <button onClick={() => setOpen(!open)} className="text-violet-300" data-testid={`task-expand-${t.id}`}>{open ? <ChevronDown size={15} /> : <ChevronRight size={15} />}</button>
        <Badge s={t.status} testid={`task-status-${t.id}`} />
        <span className="min-w-0 flex-1 truncate text-sm font-semibold text-violet-50">{t.title}</span>
        <span className="mono order-last w-full pl-6 text-[10px] text-violet-400/60 sm:order-none sm:w-auto sm:pl-0">{t.worker} · {t.type} · {timeAgo(t.created_at)}</span>
        <div className="flex gap-1">
          {(ACTIONS[t.status] || []).map(([a, label, I, cls]) => (
            <button key={a} className={`btn ${cls} !px-2 !py-1 !text-[11px]`} onClick={() => act(a)} data-testid={`task-${a}-${t.id}`}><I size={12} />{label}</button>
          ))}
        </div>
      </div>
      {t.resources?.length > 0 && <div className="mono ml-6 mt-1 text-[10px] text-violet-400/50">locks: {t.resources.join(", ")}{t.conflict_with?.length ? ` · waiting on ${t.conflict_with.map((x) => x.slice(0, 8)).join(", ")}` : ""}</div>}
      {open && (
        <div className="ml-6 mt-3 space-y-3">
          <div>
            <div className="label mb-1.5">Pipeline trace</div>
            <ol className="space-y-1 border-l border-violet-500/25 pl-3">
              {t.steps.map((s, i) => (
                <li key={i} className="text-[11.5px] text-violet-200/80">
                  <span className="mono mr-2 font-semibold text-violet-300">{s.stage}</span><Badge s={s.status} /> <span className="ml-1">{s.detail}</span>
                  <span className="mono ml-2 text-[9.5px] text-violet-400/40">{new Date(s.ts).toLocaleTimeString()}</span>
                </li>
              ))}
            </ol>
          </div>
          <div className="mono text-[10.5px] text-violet-300/60">params: {JSON.stringify(t.params)}</div>
          {t.error && <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-2 text-xs text-rose-300">{t.error}</div>}
          {t.result && (
            <div className="rounded-lg bg-black/25 p-3">
              <div className="text-sm text-violet-50">{t.result.summary}</div>
              {t.result.files && <div className="mono mt-1 text-[11px] text-violet-300/70">files: {t.result.files.join(", ")} {onOpenApp && <button className="ml-2 underline" onClick={() => onOpenApp("files")}>open workspace</button>}</div>}
              {t.result.output && <pre className="mono mt-2 max-h-60 overflow-auto whitespace-pre-wrap text-[11px] text-violet-100/80 scroll-thin">{t.result.output}</pre>}
              {t.result.text && <p className="mt-2 max-h-40 overflow-auto text-xs text-violet-200/70 scroll-thin">{t.result.text}</p>}
              {t.result.memories && <ul className="mt-2 list-disc pl-5 text-xs text-violet-200/80">{t.result.memories.map((m, i) => <li key={i}>{m}</li>)}</ul>}
              {t.result.validation && <Validation v={t.result.validation} />}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
