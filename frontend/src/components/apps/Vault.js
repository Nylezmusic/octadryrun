import { useState } from "react";
import { Plus, Eye, EyeOff, Trash2, KeyRound, Copy } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg, timeAgo } from "../../lib/api";
import { useApi } from "../../lib/live";
import { Pane, Empty } from "../os/ui";
import { useAuth, can } from "../../context/Auth";

const Secret = ({ s }) => {
  const [ask, setAsk] = useState(false);
  const [pw, setPw] = useState("");
  const [val, setVal] = useState(null);
  const reveal = async () => {
    try { const r = await api.post(`/vault/${s.name}/reveal`, { password: pw }); setVal(r.data.value); setAsk(false); setPw(""); setTimeout(() => setVal(null), 30000); } catch (e) { toast.error(errMsg(e)); }
  };
  const del = async () => { try { const r = await api.post(`/vault/${s.name}/delete`); toast.message(`Deletion → ${r.data.status}. ORCHA approval required.`); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <div className="card mb-2 p-3" data-testid={`vault-secret-${s.name}`}>
      <div className="flex items-center gap-2">
        <KeyRound size={14} className="text-violet-300" />
        <span className="mono flex-1 text-sm text-white">{s.name}</span>
        <span className="mono text-[10px] text-violet-400/60">{s.algorithm}</span>
        <button className="btn !p-1.5" onClick={() => (val ? setVal(null) : setAsk(!ask))} data-testid={`vault-reveal-${s.name}`}>{val ? <EyeOff size={12} /> : <Eye size={12} />}</button>
        <button className="btn btn-danger !p-1.5" onClick={del} data-testid={`vault-delete-${s.name}`}><Trash2 size={12} /></button>
      </div>
      {s.note && <div className="mt-1 text-[11px] text-violet-300/60">{s.note}</div>}
      <div className="mono mt-1 text-[10px] text-violet-400/50">stored {timeAgo(s.created_at)} · last revealed {timeAgo(s.last_revealed_at)}</div>
      {ask && <div className="mt-2 flex gap-2"><input type="password" autoFocus className="field" placeholder="Re-enter your password (step-up)" value={pw} onChange={(e) => setPw(e.target.value)} onKeyDown={(e) => e.key === "Enter" && reveal()} data-testid={`vault-reveal-password-${s.name}`} /><button className="btn btn-primary" onClick={reveal} data-testid={`vault-reveal-confirm-${s.name}`}>Reveal</button></div>}
      {val !== null && <div className="mono mt-2 flex items-center gap-2 rounded-lg bg-black/50 p-2 text-xs text-emerald-300" data-testid={`vault-value-${s.name}`}><span className="flex-1 break-all">{val}</span><button onClick={() => navigator.clipboard?.writeText(val)}><Copy size={12} /></button></div>}
    </div>
  );
};

export default function Vault() {
  const { user } = useAuth();
  const allowed = can(user, "vault.manage");
  const { data, error, reload } = useApi(allowed ? "/vault" : null, ["audit"]);
  const [f, setF] = useState({ name: "", value: "", note: "" });
  const add = async () => { try { await api.post("/vault", f); toast.success("Encrypted & stored"); setF({ name: "", value: "", note: "" }); reload(); } catch (e) { toast.error(errMsg(e)); } };
  if (!allowed) return <Empty>AUTHORITY: your role ({user.role}) lacks permission 'vault.manage'.</Empty>;
  if (error) return <Empty>{error}</Empty>;
  return (
    <Pane>
      <p className="mb-3 text-xs leading-relaxed text-violet-300/70">Secrets are encrypted server-side with AES-256-GCM (name bound as associated data). Values never reach the browser unless revealed after password step-up; deletion requires ORCHA approval.</p>
      <div className="card mb-4 grid gap-2 p-3 sm:grid-cols-[1fr_1.4fr_1fr_auto]">
        <input className="field mono" placeholder="NAME_OF_SECRET" value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} data-testid="vault-name-input" />
        <input className="field mono" type="password" placeholder="value" value={f.value} onChange={(e) => setF({ ...f, value: e.target.value })} data-testid="vault-value-input" />
        <input className="field" placeholder="note (optional)" value={f.note} onChange={(e) => setF({ ...f, note: e.target.value })} data-testid="vault-note-input" />
        <button className="btn btn-primary justify-center" onClick={add} disabled={!f.name || !f.value} data-testid="vault-add-secret-button"><Plus size={13} /> Store</button>
      </div>
      {(data || []).length === 0 ? <Empty>Vault is empty.</Empty> : data.map((s) => <Secret key={s.id} s={s} />)}
    </Pane>
  );
}
