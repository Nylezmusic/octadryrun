import { useState } from "react";
import { Plus, Trash2, Search } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg, timeAgo } from "../../lib/api";
import { useApi } from "../../lib/live";
import { Pane, Empty } from "../os/ui";

export default function Memory() {
  const [q, setQ] = useState("");
  const [text, setText] = useState("");
  const { data, reload } = useApi(`/memory?q=${encodeURIComponent(q)}`, ["task", "doc1"]);
  const add = async () => { try { await api.post("/memory", { text }); setText(""); reload(); toast.success("Remembered"); } catch (e) { toast.error(errMsg(e)); } };
  const del = async (id) => { await api.delete(`/memory/${id}`); reload(); };
  return (
    <Pane>
      <p className="mb-3 text-xs text-violet-300/70">Persistent knowledge. MARIN retrieves the most relevant entries (keyword scoring) and injects them into every conversation.</p>
      <div className="mb-3 flex gap-2"><input className="field" placeholder="Something MARIN should remember…" value={text} onChange={(e) => setText(e.target.value)} onKeyDown={(e) => e.key === "Enter" && text && add()} data-testid="memory-add-input" /><button className="btn btn-primary" onClick={add} disabled={!text} data-testid="memory-add-button"><Plus size={13} /> Add</button></div>
      <div className="relative mb-3"><Search size={13} className="absolute left-2.5 top-1/2 -translate-y-1/2 text-violet-400/60" /><input className="field pl-8" placeholder="Search memories" value={q} onChange={(e) => setQ(e.target.value)} data-testid="memory-search-input" /></div>
      {(data || []).length === 0 && <Empty>No memories found.</Empty>}
      {(data || []).map((m) => (
        <div key={m.id} className="card group mb-2 flex items-start gap-2 p-3" data-testid={`memory-item-${m.id}`}>
          <div className="flex-1"><div className="text-sm text-violet-50">{m.text}</div><div className="mono mt-1 text-[10px] text-violet-400/50">{m.source} · {timeAgo(m.created_at)}</div></div>
          <button className="btn btn-danger !p-1.5 opacity-60 group-hover:opacity-100" onClick={() => del(m.id)} data-testid={`memory-delete-${m.id}`}><Trash2 size={12} /></button>
        </div>
      ))}
    </Pane>
  );
}
