import { useState } from "react";
import { Hammer, Plus, CheckCircle2, XCircle } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { useApi } from "../../lib/live";
import { Badge, Pane, Tabs, TaskRow, Spin } from "../os/ui";

const ROADMAP = [
  ["N0", "Web desktop (PRISM) + backend services", "operational"],
  ["N1", "Docker Compose packaging (backend, frontend, MongoDB)", "partial"],
  ["N2", "Linux runtime: Debian + cage kiosk + Chromium app mode (mkosi)", "planned"],
  ["N3", "UEFI boot via systemd-boot, unified kernel images, Secure Boot signing", "planned"],
  ["N4", "VM test matrix: QEMU + OVMF (x86_64, aarch64) in CI", "planned"],
  ["N5", "Recovery environment + A/B image slots", "planned"],
  ["N6", "Installer (guided, non-destructive by default, explicit ORCHA consent)", "planned"],
  ["N7", "Hardware compatibility program", "planned"],
];

const Kit = () => {
  const status = useApi("/bootcoder/status");
  const tasks = useApi("/tasks?type=boot_script&limit=10", ["task"]);
  const [arch, setArch] = useState("x86_64");
  const [host, setHost] = useState("octa-prism");
  const gen = async () => { try { const r = await api.post("/tasks", { type: "boot_script", title: `Build kit ${arch}`, params: { arch, hostname: host } }); toast.message(`Bootcoder → ${r.data.status}`); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <Pane className="space-y-4">
      {status.data ? (
        <div className="card p-3" data-testid="bootcoder-toolchain">
          <div className="label mb-2">Toolchain detection (this environment)</div>
          <div className="grid grid-cols-2 gap-1 sm:grid-cols-3">{Object.entries(status.data.tools).map(([t, ok]) => <div key={t} className="mono flex items-center gap-1.5 text-[11px] text-violet-100/80">{ok ? <CheckCircle2 size={12} className="text-emerald-400" /> : <XCircle size={12} className="text-rose-400" />}{t}</div>)}</div>
          <div className="mt-2 text-xs text-amber-200/80" data-testid="bootcoder-verdict">{status.data.verdict}</div>
        </div>
      ) : <Spin />}
      <div className="card flex flex-wrap items-end gap-2 p-3">
        <div><div className="label mb-1">Arch</div><select className="field" value={arch} onChange={(e) => setArch(e.target.value)} data-testid="bootcoder-arch"><option>x86_64</option><option>aarch64</option></select></div>
        <div className="flex-1"><div className="label mb-1">Hostname</div><input className="field" value={host} onChange={(e) => setHost(e.target.value)} data-testid="bootcoder-hostname" /></div>
        <button className="btn btn-primary" onClick={gen} data-testid="bootcoder-generate-button"><Hammer size={13} /> Generate build kit</button>
      </div>
      <p className="text-[11px] text-violet-300/60">Scripts write only into <span className="mono">./out</span> and boot images in an isolated QEMU VM with a copy-on-write overlay. They never touch physical disks, partitions, firmware or boot order.</p>
      {(tasks.data || []).map((t) => <TaskRow key={t.id} t={t} />)}
    </Pane>
  );
};

const Sources = () => {
  const { data } = useApi("/bootcoder/files");
  const [sel, setSel] = useState(0);
  if (!data) return <Spin />;
  return (
    <div className="flex h-full flex-col sm:flex-row">
      <div className="shrink-0 border-b border-violet-500/15 p-2 sm:w-48 sm:border-b-0 sm:border-r">{data.map((f, i) => <button key={f.path} onClick={() => setSel(i)} className={`mono mb-0.5 block w-full truncate rounded px-2 py-1 text-left text-[11px] ${sel === i ? "bg-violet-500/20 text-white" : "text-violet-200/70"}`} data-testid={`bootcoder-file-${f.path}`}>{f.path}</button>)}</div>
      <pre className="mono min-h-0 flex-1 overflow-auto whitespace-pre-wrap bg-black/40 p-3 text-[11.5px] text-violet-100/85 scroll-thin">{data[sel]?.content}</pre>
    </div>
  );
};

const Hardware = () => {
  const { data, reload } = useApi("/bootcoder/hardware");
  const [f, setF] = useState({ device: "", category: "laptop", status: "untested", notes: "" });
  const add = async () => { try { await api.post("/bootcoder/hardware", f); setF({ ...f, device: "", notes: "" }); reload(); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <Pane>
      <div className="card mb-3 grid gap-2 p-3 sm:grid-cols-[1.5fr_1fr_1fr_1.5fr_auto]">
        <input className="field" placeholder="Device / model" value={f.device} onChange={(e) => setF({ ...f, device: e.target.value })} data-testid="hardware-device-input" />
        <select className="field" value={f.category} onChange={(e) => setF({ ...f, category: e.target.value })}>{["laptop", "desktop", "sbc", "vm", "gpu", "other"].map((c) => <option key={c}>{c}</option>)}</select>
        <select className="field" value={f.status} onChange={(e) => setF({ ...f, status: e.target.value })} data-testid="hardware-status-select">{["untested", "works", "partial", "fails"].map((c) => <option key={c}>{c}</option>)}</select>
        <input className="field" placeholder="notes" value={f.notes} onChange={(e) => setF({ ...f, notes: e.target.value })} />
        <button className="btn btn-primary" onClick={add} disabled={!f.device} data-testid="hardware-add-button"><Plus size={13} /></button>
      </div>
      {(data || []).map((h) => <div key={h.id} className="card mb-1.5 flex items-center gap-3 p-2.5 text-xs"><span className="flex-1 font-semibold text-white">{h.device}</span><span className="mono text-violet-300/60">{h.category}</span><Badge s={{ works: "operational", partial: "partial", fails: "failed" }[h.status] || "planned"}>{h.status}</Badge><span className="text-violet-200/60">{h.notes}</span></div>)}
    </Pane>
  );
};

export default function Bootcoder() {
  const [tab, setTab] = useState("kit");
  return (
    <div className="flex h-full flex-col">
      <Tabs tabs={[["kit", "Build kit"], ["roadmap", "Native roadmap"], ["src", "Scripts"], ["hw", "Hardware"]]} value={tab} onChange={setTab} />
      <div className="min-h-0 flex-1">
        {tab === "kit" && <Kit />}
        {tab === "src" && <Sources />}
        {tab === "hw" && <Hardware />}
        {tab === "roadmap" && <Pane>{ROADMAP.map(([k, t, s]) => <div key={k} className="card mb-2 flex items-center gap-3 p-3" data-testid={`roadmap-${k}`}><span className="mono text-xs text-violet-400">{k}</span><span className="flex-1 text-sm text-violet-50">{t}</span><Badge s={s} /></div>)}</Pane>}
      </div>
    </div>
  );
}
