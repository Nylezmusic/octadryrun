import { useState } from "react";
import { UserPlus, Trash2, ShieldCheck } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg, timeAgo } from "../../lib/api";
import { useApi } from "../../lib/live";
import { useAuth, can } from "../../context/Auth";
import { Badge, Pane, Tabs, TaskRow, Empty, Spin } from "../os/ui";

const Approvals = () => {
  const { data } = useApi("/tasks?status=awaiting_approval", ["task"]);
  return <Pane>{!data ? <Spin /> : data.length === 0 ? <Empty><ShieldCheck className="mb-2 text-emerald-400" />No sensitive operations waiting for ORCHA.</Empty> : data.map((t) => <TaskRow key={t.id} t={t} />)}</Pane>;
};

const Audit = () => {
  const [r, setR] = useState("");
  const { data } = useApi(`/security/audit?limit=300${r ? `&result=${r}` : ""}`, ["audit"]);
  return (
    <Pane>
      <div className="mb-3 flex gap-1">{["", "allowed", "denied", "locked"].map((x) => <button key={x || "all"} className={`btn !px-2 !py-1 !text-[11px] ${r === x ? "btn-primary" : ""}`} onClick={() => setR(x)} data-testid={`audit-filter-${x || "all"}`}>{x || "all"}</button>)}</div>
      {(data || []).map((a) => (
        <div key={a.id} className="mono flex flex-wrap items-center gap-2 border-b border-violet-500/10 py-1.5 text-[11px]" data-testid="audit-row">
          <span className="w-16 text-violet-400/50">{timeAgo(a.ts)}</span><Badge s={a.result} /><span className="text-violet-300">{a.component}</span>
          <span className="text-violet-50">{a.action}</span><span className="text-violet-300/60">{a.actor}</span><span className="text-violet-200/50">{a.detail}</span>
        </div>
      ))}
    </Pane>
  );
};

const Trust = () => {
  const { data, reload } = useApi("/security/trust", ["audit"]);
  const [pw, setPw] = useState("");
  const stepup = async () => { try { await api.post("/auth/stepup", { password: pw }); setPw(""); toast.success("Step-up verified"); reload(); } catch (e) { toast.error(errMsg(e)); } };
  if (!data) return <Spin />;
  return (
    <Pane className="space-y-4">
      <div className="flex flex-wrap items-end gap-4">
        <div><div className="label">{data.protocol}</div><div className="font-display text-5xl font-extrabold text-white" data-testid="trust-score">{data.score}<span className="text-xl text-violet-400/60">/{data.max}</span></div></div>
        <Badge s={data.level === "HIGH" ? "operational" : data.level === "MEDIUM" ? "partial" : "failed"}>{data.level} trust</Badge>
      </div>
      <p className="rounded-lg border border-amber-500/25 bg-amber-500/5 p-2.5 text-xs text-amber-100/80">{data.disclaimer}</p>
      <div className="grid gap-2 sm:grid-cols-2">
        {data.factors.map((f, i) => (
          <div key={f.name} className="card p-3" data-testid={`trust-factor-${i}`}>
            <div className="flex justify-between text-sm font-semibold text-violet-50"><span>{i + 1}. {f.name}</span><span className="mono">{f.points}/3</span></div>
            <div className="mt-1.5 flex gap-1">{[1, 2, 3].map((n) => <div key={n} className={`h-1.5 flex-1 rounded-full ${n <= f.points ? "bg-violet-400" : "bg-violet-500/15"}`} />)}</div>
            <div className="mt-1.5 text-[11px] text-violet-300/60">{f.detail}</div>
          </div>
        ))}
      </div>
      <div className="card flex flex-wrap items-center gap-2 p-3">
        <span className="text-xs text-violet-200/80">Step-up verification (re-enter password):</span>
        <input type="password" className="field !w-48" value={pw} onChange={(e) => setPw(e.target.value)} data-testid="trust-stepup-password" />
        <button className="btn btn-primary" onClick={stepup} disabled={!pw} data-testid="trust-stepup-button">Verify</button>
      </div>
    </Pane>
  );
};

const Users = () => {
  const { data, reload } = useApi("/authority/users");
  const [f, setF] = useState({ email: "", password: "", name: "", role: "operator" });
  const create = async () => { try { await api.post("/authority/users", f); toast.success("User created"); setF({ ...f, email: "", password: "", name: "" }); reload(); } catch (e) { toast.error(errMsg(e)); } };
  const del = async (id) => { try { await api.delete(`/authority/users/${id}`); reload(); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <Pane className="space-y-4">
      <div className="card grid gap-2 p-3 sm:grid-cols-5">
        <input className="field" placeholder="email" value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} data-testid="authority-user-email" />
        <input className="field" placeholder="name" value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} data-testid="authority-user-name" />
        <input className="field" type="password" placeholder="password (8+)" value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} data-testid="authority-user-password" />
        <select className="field" value={f.role} onChange={(e) => setF({ ...f, role: e.target.value })} data-testid="authority-user-role"><option value="operator">operator</option><option value="observer">observer</option></select>
        <button className="btn btn-primary justify-center" onClick={create} data-testid="authority-user-create"><UserPlus size={13} /> Add</button>
      </div>
      {(data || []).map((u) => (
        <div key={u.id} className="card flex items-center gap-3 p-3" data-testid={`authority-user-${u.email}`}>
          <div className="flex-1"><div className="text-sm font-semibold text-white">{u.name}</div><div className="mono text-[11px] text-violet-300/60">{u.email}</div></div>
          <Badge s={u.role === "orcha" ? "operational" : "queued"}>{u.role}</Badge>
          {u.role !== "orcha" && <button className="btn btn-danger !p-1.5" onClick={() => del(u.id)} data-testid={`authority-user-delete-${u.email}`}><Trash2 size={12} /></button>}
        </div>
      ))}
    </Pane>
  );
};

export default function Security() {
  const { user } = useAuth();
  const [tab, setTab] = useState("approvals");
  const tabs = [["approvals", "Approvals"], ["trust", "OCTAVY 8×3"]];
  if (can(user, "security.read")) tabs.push(["audit", "Audit log"]);
  if (can(user, "authority.manage")) tabs.push(["users", "AUTHORITY users"]);
  return (
    <div className="flex h-full flex-col">
      <Tabs tabs={tabs} value={tab} onChange={setTab} />
      <div className="min-h-0 flex-1">
        {tab === "approvals" && <Approvals />}
        {tab === "audit" && <Audit />}
        {tab === "trust" && <Trust />}
        {tab === "users" && <Users />}
      </div>
    </div>
  );
}
