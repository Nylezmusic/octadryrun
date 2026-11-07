import { useEffect, useState } from "react";
import { Save, Activity, Download, MonitorDown, CheckCircle2, XCircle } from "lucide-react";
import { toast } from "sonner";
import { api, download, errMsg } from "../../lib/api";
import { useApi } from "../../lib/live";
import { useAuth } from "../../context/Auth";
import { Pane, Spin } from "../os/ui";

let deferredPrompt = null;
window.addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); deferredPrompt = e; });

export default function Settings() {
  const { user } = useAuth();
  const { data } = useApi("/settings");
  const status = useApi("/system/status", ["task"]);
  const [s, setS] = useState(null);
  const [check, setCheck] = useState(null);
  useEffect(() => { if (data) setS(data.settings); }, [data]);
  if (!s) return <Spin />;
  const provider = data.providers[s.provider];
  const save = async () => { try { await api.put("/settings", s); toast.success("Settings saved"); } catch (e) { toast.error(errMsg(e)); } };
  const run = async () => { try { const r = await api.post("/system/selfcheck"); setCheck(r.data); } catch (e) { toast.error(errMsg(e)); } };
  const install = async () => { if (!deferredPrompt) return toast.message("Use your browser menu → Install app / Add to Home Screen"); deferredPrompt.prompt(); deferredPrompt = null; };
  return (
    <Pane className="space-y-5">
      <section>
        <div className="label mb-2">AI provider adapter</div>
        <div className="card grid gap-2 p-3 sm:grid-cols-2">
          <select className="field" value={s.provider} onChange={(e) => setS({ ...s, provider: e.target.value, model: data.providers[e.target.value].models[0] || "" })} data-testid="settings-provider-select">
            {Object.entries(data.providers).map(([k, p]) => <option key={k} value={k}>{p.label}</option>)}
          </select>
          {s.provider !== "ollama" ? (
            <select className="field" value={s.model} onChange={(e) => setS({ ...s, model: e.target.value })} data-testid="settings-model-select">{provider.models.map((m) => <option key={m}>{m}</option>)}</select>
          ) : (
            <>
              <input className="field mono text-xs" placeholder="http://your-host:11434" value={s.ollama_url} onChange={(e) => setS({ ...s, ollama_url: e.target.value })} data-testid="settings-ollama-url" />
              <input className="field mono text-xs" placeholder="llama3.1" value={s.ollama_model} onChange={(e) => setS({ ...s, ollama_model: e.target.value })} data-testid="settings-ollama-model" />
            </>
          )}
          <div className="sm:col-span-2"><div className="label mb-1">PIGGYBANK token budget (0 = unlimited)</div><input type="number" className="field" value={s.token_budget} onChange={(e) => setS({ ...s, token_budget: Number(e.target.value) })} data-testid="settings-budget-input" /></div>
          <button className="btn btn-primary w-fit" onClick={save} data-testid="settings-save-button"><Save size={13} /> Save</button>
        </div>
        <p className="mt-1.5 text-[11px] text-violet-300/50">Ollama must be reachable from the backend server; it cannot reach a model on your laptop from the cloud preview.</p>
      </section>
      <section>
        <div className="label mb-2">System</div>
        {status.data && <div className="mono card grid grid-cols-2 gap-1 p-3 text-[11px] text-violet-100/80 sm:grid-cols-3" data-testid="settings-system-status">
          <span>build {status.data.version}</span><span>model {status.data.model}</span><span>tasks {status.data.tasks}</span><span>running {status.data.running}</span><span>locks {status.data.locks}</span><span>live clients {status.data.ws_clients}</span>
        </div>}
        <div className="mt-2 flex flex-wrap gap-2">
          <button className="btn" onClick={run} data-testid="settings-selfcheck-button"><Activity size={13} /> Run self-check</button>
          <button className="btn" onClick={() => download("/system/export-source", "octa-hybrid-os-source.zip").catch((e) => toast.error(errMsg(e)))} data-testid="settings-export-source-button"><Download size={13} /> Export source</button>
          <button className="btn" onClick={install} data-testid="settings-install-pwa-button"><MonitorDown size={13} /> Install as app</button>
          <a className="btn" href={`${process.env.REACT_APP_BACKEND_URL}/api/docs`} target="_blank" rel="noreferrer" data-testid="settings-api-docs-link">API docs</a>
        </div>
        {check && <div className="card mt-2 space-y-1 p-3" data-testid="settings-selfcheck-results">{check.results.map((r) => <div key={r.check} className="flex items-center gap-2 text-xs text-violet-100/80">{r.passed ? <CheckCircle2 size={13} className="text-emerald-400" /> : <XCircle size={13} className="text-rose-400" />}<span className="mono">{r.check}</span><span className="text-violet-300/60">{r.detail}</span></div>)}</div>}
      </section>
      <section>
        <div className="label mb-2">Signed in</div>
        <div className="mono text-xs text-violet-100/80">{user.email} · role {user.role}</div>
      </section>
    </Pane>
  );
}
