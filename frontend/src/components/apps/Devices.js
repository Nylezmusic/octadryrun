import { Trash2, Monitor, Smartphone } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg, timeAgo } from "../../lib/api";
import { useApi } from "../../lib/live";
import { Badge, Pane, Empty } from "../os/ui";

export default function Devices() {
  const { data, reload } = useApi("/devices");
  const mine = localStorage.getItem("octa_device");
  const trust = async (d) => { try { await api.post(`/devices/${d.id}/trust`, { trusted: !d.trusted }); reload(); } catch (e) { toast.error(errMsg(e)); } };
  const del = async (d) => { try { await api.delete(`/devices/${d.id}`); reload(); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <Pane>
      <p className="mb-3 text-xs text-violet-300/70">Browser sessions that signed in as you. Trusted devices raise the OCTAVY 8×3 score. Hardware/network discovery is not implemented.</p>
      {(data || []).length === 0 && <Empty>No devices registered.</Empty>}
      {(data || []).map((d) => {
        const I = /Mobile/.test(d.label) ? Smartphone : Monitor;
        return (
          <div key={d.id} className="card mb-2 flex flex-wrap items-center gap-3 p-3" data-testid={`device-${d.id}`}>
            <I size={18} className="text-violet-300" />
            <div className="min-w-0 flex-1">
              <div className="text-sm font-semibold text-white">{d.label} {d.id === mine && <span className="ml-1 text-[10px] text-emerald-300">(this device)</span>}</div>
              <div className="mono truncate text-[10px] text-violet-400/60">{d.platform} · {d.screen} · {d.ip} · seen {timeAgo(d.last_seen)}</div>
            </div>
            <Badge s={d.trusted ? "operational" : "planned"}>{d.trusted ? "trusted" : "untrusted"}</Badge>
            <button className="btn !px-2 !py-1 !text-[11px]" onClick={() => trust(d)} data-testid={`device-trust-${d.id}`}>{d.trusted ? "Untrust" : "Trust"}</button>
            <button className="btn btn-danger !p-1.5" onClick={() => del(d)} data-testid={`device-remove-${d.id}`}><Trash2 size={12} /></button>
          </div>
        );
      })}
    </Pane>
  );
}
