import { useState } from "react";
import { Search, Download, FileText, Plus } from "lucide-react";
import { toast } from "sonner";
import { api, download, errMsg, timeAgo } from "../../lib/api";
import { useApi } from "../../lib/live";
import { Badge, Pane, Tabs, Empty } from "../os/ui";

const KINDS = ["", "execution", "planned", "denied", "decision", "conversation", "recovery", "handoff", "build", "system"];

const Logs = () => {
  const [q, setQ] = useState("");
  const [kind, setKind] = useState("");
  const { data } = useApi(`/doc1/logs?limit=300&q=${encodeURIComponent(q)}&kind=${kind}`, ["doc1"]);
  return (
    <Pane>
      <div className="mb-3 flex flex-wrap gap-2">
        <div className="relative min-w-[180px] flex-1"><Search size={13} className="absolute left-2.5 top-1/2 -translate-y-1/2 text-violet-400/60" /><input className="field pl-8" placeholder="Search DOC1" value={q} onChange={(e) => setQ(e.target.value)} data-testid="doc1-search-input" /></div>
        <select className="field !w-40" value={kind} onChange={(e) => setKind(e.target.value)} data-testid="doc1-kind-filter">{KINDS.map((k) => <option key={k} value={k}>{k || "all kinds"}</option>)}</select>
      </div>
      <p className="mb-2 text-[11px] text-violet-300/50"><b>execution</b> = actually executed · <b>planned</b> = task created, not yet run · <b>denied</b> = refused by policy.</p>
      {(data || []).map((l) => (
        <div key={l.id} className="flex flex-wrap items-start gap-2 border-b border-violet-500/10 py-1.5 text-xs" data-testid="doc1-log-row">
          <span className="mono w-16 shrink-0 text-[10px] text-violet-400/50">{timeAgo(l.ts)}</span><Badge s={l.kind} />
          <span className="mono text-[10.5px] text-violet-300">{l.actor}</span><span className="min-w-0 flex-1 break-words text-violet-100/80">{l.message}</span>
        </div>
      ))}
      {data?.length === 0 && <Empty>No matching entries.</Empty>}
    </Pane>
  );
};

const Docs = () => {
  const { data } = useApi("/doc1/documents", ["task"]);
  const [sel, setSel] = useState(null);
  return (
    <Pane>
      {(data || []).length === 0 && <Empty>No documents. Ask MARIN: "Document the OCTA security model".</Empty>}
      {(data || []).map((d) => (
        <div key={d.id} className="card mb-2 p-3">
          <button className="flex w-full items-center gap-2 text-left" onClick={() => setSel(sel === d.id ? null : d.id)} data-testid={`doc1-document-${d.id}`}><FileText size={14} className="text-violet-300" /><span className="flex-1 text-sm font-semibold text-white">{d.title}</span><span className="mono text-[10px] text-violet-400/60">{timeAgo(d.created_at)}</span></button>
          {sel === d.id && <pre className="mt-2 max-h-80 overflow-auto whitespace-pre-wrap text-xs leading-relaxed text-violet-100/80 scroll-thin">{d.content}</pre>}
        </div>
      ))}
    </Pane>
  );
};

const Handoffs = () => {
  const { data, reload } = useApi("/doc1/handoffs", ["doc1"]);
  const make = async () => { try { await api.post("/doc1/handoff"); toast.success("Handoff generated"); reload(); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <Pane>
      <button className="btn btn-primary mb-3" onClick={make} data-testid="doc1-generate-handoff"><Plus size={13} /> Generate session handoff</button>
      {(data || []).map((h, i) => (
        <details key={h.id} open={i === 0} className="card mb-2 p-3" data-testid={`doc1-handoff-${h.id}`}>
          <summary className="cursor-pointer text-sm font-semibold text-white">Handoff · {new Date(h.created_at).toLocaleString()}</summary>
          <pre className="mono mt-2 max-h-80 overflow-auto whitespace-pre-wrap text-[11px] text-violet-100/80 scroll-thin">{h.content}</pre>
        </details>
      ))}
    </Pane>
  );
};

export default function Doc1() {
  const [tab, setTab] = useState("logs");
  const exp = (fmt) => download(`/doc1/export?fmt=${fmt}`, `doc1-export.${fmt}`).catch((e) => toast.error(errMsg(e)));
  return (
    <div className="flex h-full flex-col">
      <div className="flex shrink-0 flex-wrap items-center gap-2 px-3 pt-3">
        <span className="label flex-1">Continuity engine · persistent</span>
        {["txt", "json", "zip"].map((f) => <button key={f} className="btn !px-2 !py-1 !text-[11px]" onClick={() => exp(f)} data-testid={`doc1-export-${f}-button`}><Download size={12} /> {f.toUpperCase()}</button>)}
      </div>
      <Tabs tabs={[["logs", "Logs"], ["docs", "Documents"], ["handoffs", "Handoffs"]]} value={tab} onChange={setTab} />
      <div className="min-h-0 flex-1">{tab === "logs" ? <Logs /> : tab === "docs" ? <Docs /> : <Handoffs />}</div>
    </div>
  );
}
