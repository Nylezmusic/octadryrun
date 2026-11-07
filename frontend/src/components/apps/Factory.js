import { useState } from "react";
import { Rocket, Power, Play, Plus } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { useApi } from "../../lib/live";
import { Badge, Pane, Empty } from "../os/ui";

const PERMS = ["code.generate", "doc1.write", "memory.rw", "web.fetch", "files.read"];

const Agent = ({ a, reload }) => {
  const [ins, setIns] = useState("");
  const act = async (x) => { try { await api.post(`/agents/${a.id}/${x}`); reload(); } catch (e) { toast.error(errMsg(e)); } };
  const run = async () => { try { const r = await api.post(`/agents/${a.id}/run`, { instructions: ins }); setIns(""); toast.message(`Task → ${r.data.status}. Result in ORCHESTRA.`); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <div className="card mb-2 p-3" data-testid={`agent-${a.name}`}>
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-display text-base font-bold text-white">{a.name}</span><Badge s={a.status === "deployed" ? "operational" : a.status === "retired" ? "cancelled" : "queued"}>{a.status}</Badge>
        <span className="mono flex-1 text-[10px] text-violet-400/60">runs: {a.runs}</span>
        {a.status !== "deployed" ? <button className="btn btn-ok !px-2 !py-1 !text-[11px]" onClick={() => act("deploy")} data-testid={`agent-deploy-${a.name}`}><Rocket size={12} /> Deploy</button>
          : <button className="btn !px-2 !py-1 !text-[11px]" onClick={() => act("retire")} data-testid={`agent-retire-${a.name}`}><Power size={12} /> Retire</button>}
      </div>
      <div className="mt-1 text-xs text-violet-200/70">{a.purpose}</div>
      <div className="mt-1 flex flex-wrap gap-1">{a.permissions.map((p) => <span key={p} className="mono rounded bg-violet-500/10 px-1.5 text-[10px] text-violet-200">{p}</span>)}</div>
      {a.status === "deployed" && <div className="mt-2 flex gap-2"><input className="field" placeholder="Instructions for this agent" value={ins} onChange={(e) => setIns(e.target.value)} data-testid={`agent-run-input-${a.name}`} /><button className="btn btn-primary" onClick={run} disabled={!ins} data-testid={`agent-run-${a.name}`}><Play size={12} /> Run</button></div>}
    </div>
  );
};

export default function Factory() {
  const { data, reload } = useApi("/agents", ["task"]);
  const [f, setF] = useState({ name: "", purpose: "", system_prompt: "", permissions: [] });
  const create = async () => { try { await api.post("/agents", f); toast.success("Agent configured"); setF({ name: "", purpose: "", system_prompt: "", permissions: [] }); reload(); } catch (e) { toast.error(errMsg(e)); } };
  const toggle = (p) => setF({ ...f, permissions: f.permissions.includes(p) ? f.permissions.filter((x) => x !== p) : [...f.permissions, p] });
  return (
    <Pane>
      <div className="label mb-2">CREATE5 FACTORY · new agent</div>
      <div className="card mb-4 space-y-2 p-3">
        <div className="grid gap-2 sm:grid-cols-2">
          <input className="field" placeholder="Agent name (e.g. SCRIBE)" value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} data-testid="factory-agent-name" />
          <input className="field" placeholder="Purpose" value={f.purpose} onChange={(e) => setF({ ...f, purpose: e.target.value })} data-testid="factory-agent-purpose" />
        </div>
        <textarea className="field h-20 text-xs" placeholder="System prompt / persona" value={f.system_prompt} onChange={(e) => setF({ ...f, system_prompt: e.target.value })} data-testid="factory-agent-prompt" />
        <div className="flex flex-wrap gap-1.5">{PERMS.map((p) => <button key={p} className={`btn !px-2 !py-0.5 !text-[10.5px] ${f.permissions.includes(p) ? "btn-primary" : ""}`} onClick={() => toggle(p)} data-testid={`factory-perm-${p}`}>{p}</button>)}</div>
        <button className="btn btn-primary" onClick={create} disabled={!f.name || f.system_prompt.length < 10} data-testid="factory-create-button"><Plus size={13} /> Configure agent</button>
        <p className="text-[10.5px] text-violet-300/50">Declared permissions are capped to the operator set (least privilege). Agents run as LLM personas through ORCHESTRA; process isolation (CREATE5 PROXIES) is planned.</p>
      </div>
      <div className="label mb-2">CREATE5 DEPLOYER · fleet</div>
      {(data || []).length === 0 ? <Empty>No agents configured.</Empty> : data.map((a) => <Agent key={a.id} a={a} reload={reload} />)}
    </Pane>
  );
}
