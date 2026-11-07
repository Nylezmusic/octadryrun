import { useState } from "react";
import { useApi } from "../../lib/live";
import { Badge, Pane, Spin } from "../os/ui";

export default function Registry() {
  const { data } = useApi("/registry");
  const [f, setF] = useState("");
  const [sel, setSel] = useState(null);
  if (!data) return <Spin />;
  const list = data.components.filter((c) => !f || c.status === f);
  const cur = data.components.find((c) => c.key === sel);
  return (
    <div className="flex h-full flex-col md:flex-row">
      <Pane className="flex-1">
        <div className="mb-3 flex flex-wrap items-center gap-1.5" data-testid="agent-registry-status-filter">
          <button className={`btn !px-2 !py-1 !text-[11px] ${!f ? "btn-primary" : ""}`} onClick={() => setF("")} data-testid="registry-filter-all">all {data.total}</button>
          {Object.entries(data.summary).map(([s, n]) => <button key={s} className={`btn !px-2 !py-1 !text-[11px] ${f === s ? "btn-primary" : ""}`} onClick={() => setF(s)} data-testid={`registry-filter-${s}`}>{s} {n}</button>)}
        </div>
        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
          {list.map((c) => (
            <button key={c.key} onClick={() => setSel(c.key)} className={`card p-3 text-left ${sel === c.key ? "!border-violet-400/60 bg-violet-500/10" : ""}`} data-testid={`registry-component-${c.key}`}>
              <div className="flex items-center justify-between"><span className="mono text-[10px] text-violet-400/60">#{String(c.num).padStart(2, "0")}</span><Badge s={c.status} /></div>
              <div className="font-display mt-1 text-[15px] font-bold tracking-wide text-white">{c.name}</div>
              <div className="mt-0.5 text-[11.5px] leading-snug text-violet-200/60">{c.responsibility}</div>
            </button>
          ))}
        </div>
      </Pane>
      {cur && (
        <div className="w-full shrink-0 overflow-y-auto border-t border-violet-500/15 bg-black/25 p-4 scroll-thin md:w-80 md:border-l md:border-t-0" data-testid="registry-detail">
          <div className="flex items-center justify-between"><span className="mono text-xs text-violet-400/70">#{cur.num} · {cur.key}</span><Badge s={cur.status} /></div>
          <div className="font-display mt-1 text-2xl font-bold text-white">{cur.name}</div>
          <p className="mt-1 text-sm text-violet-200/70">{cur.responsibility}</p>
          <div className="label mb-1 mt-4">Capabilities</div>
          <ul className="space-y-0.5 text-xs text-violet-100/80">{cur.capabilities.map((x) => <li key={x}>— {x}</li>)}</ul>
          <div className="label mb-1 mt-4">Permission requirements</div>
          <div className="flex flex-wrap gap-1">{cur.permissions.length ? cur.permissions.map((p) => <span key={p} className="mono rounded bg-violet-500/10 px-1.5 py-0.5 text-[10.5px] text-violet-200">{p}</span>) : <span className="text-xs text-violet-300/50">internal / system</span>}</div>
          <div className="label mb-1 mt-4">Integration contract</div>
          <div className="mono text-[11px] text-violet-200/80">endpoint: {cur.contract.endpoint || "— not exposed"}<br />transport: {cur.contract.transport}<br />task types: {cur.task_types.join(", ") || "—"}</div>
          <div className="label mb-1 mt-4">Truthful status note</div>
          <p className="text-xs leading-relaxed text-amber-100/80">{cur.notes}</p>
        </div>
      )}
    </div>
  );
}
