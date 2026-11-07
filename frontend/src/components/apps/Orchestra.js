import { useState } from "react";
import { Play, Zap } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { useApi } from "../../lib/live";
import { Badge, Pane, Tabs, TaskRow, Empty, Spin } from "../os/ui";

const TEMPLATES = {
  code_generate: { project: "hello-app", instructions: "A python module greet.py with greet(name) plus pytest tests" },
  doc_write: { title: "OCTA architecture overview", instructions: "Explain the OCTA command hierarchy" },
  memory_store: { text: "ORCHA prefers concise answers" },
  memory_recall: { query: "preferences" },
  web_fetch: { url: "https://example.com" },
  boot_script: { arch: "x86_64", hostname: "octa-prism" },
  file_delete: { project: "hello-app" },
  diagnostic_sleep: { seconds: 8, resource: "demo:shared" },
  image_generate: { prompt: "purple prism" },
  mcp_call: { server: "example" },
};
const FILTERS = ["", "running", "queued", "pending_conflict", "waiting_dependency", "awaiting_approval", "completed", "failed", "denied", "cancelled"];

const Queue = ({ openApp }) => {
  const [f, setF] = useState("");
  const { data } = useApi(`/tasks?limit=150${f ? `&status=${f}` : ""}`, ["task"]);
  return (
    <Pane>
      <div className="mb-3 flex flex-wrap gap-1">
        {FILTERS.map((s) => <button key={s || "all"} className={`btn !px-2 !py-1 !text-[11px] ${f === s ? "btn-primary" : ""}`} onClick={() => setF(s)} data-testid={`orchestra-filter-${s || "all"}`}>{s ? s.replace(/_/g, " ") : "all"}</button>)}
      </div>
      {!data ? <Spin /> : data.length === 0 ? <Empty>No tasks here yet.</Empty> : data.map((t) => <TaskRow key={t.id} t={t} onOpenApp={openApp} />)}
    </Pane>
  );
};

const NewTask = ({ workers }) => {
  const [type, setType] = useState("diagnostic_sleep");
  const [title, setTitle] = useState("");
  const [params, setParams] = useState(JSON.stringify(TEMPLATES.diagnostic_sleep, null, 2));
  const [deps, setDeps] = useState("");
  const pick = (t) => { setType(t); setParams(JSON.stringify(TEMPLATES[t] || {}, null, 2)); };
  const submit = async () => {
    let p;
    try { p = JSON.parse(params); } catch { return toast.error("Params must be valid JSON"); }
    try {
      const r = await api.post("/tasks", { type, title: title || type, params: p, depends_on: deps.split(",").map((s) => s.trim()).filter(Boolean) });
      toast.success(`Task → ${r.data.status}`);
    } catch (e) { toast.error(errMsg(e)); }
  };
  const demo = async () => {
    try {
      const a = await api.post("/tasks", { type: "diagnostic_sleep", title: "Conflict demo A (holds lock 8s)", params: { seconds: 8, resource: "demo:shared" } });
      await api.post("/tasks", { type: "diagnostic_sleep", title: "Conflict demo B (same lock)", params: { seconds: 3, resource: "demo:shared" } });
      await api.post("/tasks", { type: "diagnostic_sleep", title: "Dependency demo C (after A)", params: { seconds: 2, resource: "demo:other" }, depends_on: [a.data.id] });
      toast.success("3 tasks created — watch B wait on the pending list and C wait for A");
    } catch (e) { toast.error(errMsg(e)); }
  };
  return (
    <Pane className="space-y-4">
      <div className="card flex flex-wrap items-center gap-3 p-3">
        <Zap size={16} className="text-amber-300" />
        <div className="min-w-0 flex-1 text-xs text-violet-200/80">Run a real conflict + dependency demonstration using diagnostic ENGINE tasks (no AI cost).</div>
        <button className="btn btn-primary" onClick={demo} data-testid="orchestra-conflict-demo-button"><Play size={13} /> Run demo</button>
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        <div><div className="label mb-1">Task type</div>
          <select className="field" value={type} onChange={(e) => pick(e.target.value)} data-testid="orchestra-new-task-type">
            {(workers || []).map((w) => <option key={w.type} value={w.type}>{w.type} — {w.component}{w.implemented ? "" : " (planned)"}{w.sensitive ? " · approval" : ""}</option>)}
          </select></div>
        <div><div className="label mb-1">Title</div><input className="field" value={title} onChange={(e) => setTitle(e.target.value)} placeholder={type} data-testid="orchestra-new-task-title" /></div>
      </div>
      <div><div className="label mb-1">Params (JSON)</div><textarea className="field mono h-36 text-xs" value={params} onChange={(e) => setParams(e.target.value)} data-testid="orchestra-new-task-params" /></div>
      <div><div className="label mb-1">Depends on (task ids, comma separated)</div><input className="field mono text-xs" value={deps} onChange={(e) => setDeps(e.target.value)} data-testid="orchestra-new-task-deps" /></div>
      <button className="btn btn-primary" onClick={submit} data-testid="orchestra-new-task-submit"><Play size={13} /> Submit to ORCHESTRA</button>
    </Pane>
  );
};

const Locks = ({ state }) => (
  <Pane className="space-y-5">
    <div>
      <div className="label mb-2">Held resource locks</div>
      {state.locks.length === 0 ? <div className="text-xs text-violet-300/50">No locks held.</div> : state.locks.map((l) => (
        <div key={l.resource} className="card mono mb-1.5 flex justify-between p-2 text-[11px]" data-testid="orchestra-lock"><span className="text-amber-300">{l.resource}</span><span className="text-violet-300/70">{l.title}</span></div>
      ))}
    </div>
    <div>
      <div className="label mb-2">Worker contracts</div>
      <div className="overflow-x-auto"><table className="w-full text-left text-xs">
        <thead className="text-violet-400/60"><tr><th className="py-1">type</th><th>component</th><th>permission</th><th>AI</th><th>approval</th><th>state</th></tr></thead>
        <tbody>{state.workers.map((w) => (
          <tr key={w.type} className="border-t border-violet-500/10 text-violet-100/80"><td className="mono py-1.5">{w.type}</td><td>{w.component}</td><td className="mono">{w.permission}</td><td>{w.uses_ai ? "yes" : "—"}</td><td>{w.sensitive ? "ORCHA" : "—"}</td><td><Badge s={w.implemented ? "operational" : "planned"} /></td></tr>
        ))}</tbody>
      </table></div>
    </div>
  </Pane>
);

export default function Orchestra({ openApp }) {
  const [tab, setTab] = useState("queue");
  const { data: state } = useApi("/orchestra/state", ["task"]);
  const c = state?.counts || {};
  return (
    <div className="flex h-full flex-col">
      <div className="grid shrink-0 grid-cols-3 gap-2 p-3 sm:grid-cols-6">
        {[["running", "Running"], ["queued", "Queued"], ["pending_conflict", "Pending list"], ["awaiting_approval", "Approval"], ["completed", "Completed"], ["failed", "Failed"]].map(([k, l]) => (
          <div key={k} className="card p-2.5" data-testid={`orchestra-count-${k}`}><div className="label !text-[9px]">{l}</div><div className="font-display text-xl font-bold text-white">{c[k] || 0}</div></div>
        ))}
      </div>
      <Tabs tabs={[["queue", "Queue & history"], ["new", "New task"], ["locks", "Locks & workers"]]} value={tab} onChange={setTab} />
      <div className="min-h-0 flex-1">
        {tab === "queue" && <Queue openApp={openApp} />}
        {tab === "new" && <NewTask workers={state?.workers} />}
        {tab === "locks" && (state ? <Locks state={state} /> : <Spin />)}
      </div>
    </div>
  );
}
