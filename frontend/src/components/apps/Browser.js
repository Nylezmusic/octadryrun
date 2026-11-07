import { useState } from "react";
import { Globe, ArrowRight } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { useApi } from "../../lib/live";
import { Pane, TaskRow, Empty } from "../os/ui";

export default function Browser() {
  const [url, setUrl] = useState("https://example.com");
  const { data } = useApi("/tasks?type=web_fetch&limit=30", ["task"]);
  const go = async () => {
    try { const r = await api.post("/tasks", { type: "web_fetch", title: `Read ${url}`, params: { url } }); toast.message(`NYLEZ → ${r.data.status}`); } catch (e) { toast.error(errMsg(e)); }
  };
  return (
    <div className="flex h-full flex-col">
      <form className="flex gap-2 border-b border-violet-500/15 p-3" onSubmit={(e) => { e.preventDefault(); go(); }}>
        <div className="relative flex-1"><Globe size={14} className="absolute left-2.5 top-1/2 -translate-y-1/2 text-violet-400/60" /><input className="field mono pl-8 text-xs" value={url} onChange={(e) => setUrl(e.target.value)} data-testid="browser-url-input" /></div>
        <button className="btn btn-primary" data-testid="browser-go-button">Read <ArrowRight size={13} /></button>
      </form>
      <Pane className="flex-1">
        <p className="mb-3 text-[11px] text-violet-300/60">Server-side page reader routed through ORCHESTRA and GATEKEEPER (SSRF guard blocks private/internal addresses). Text extraction only — not a rendering engine.</p>
        {(data || []).length === 0 ? <Empty>No pages read yet.</Empty> : data.map((t) => <TaskRow key={t.id} t={t} />)}
      </Pane>
    </div>
  );
}
