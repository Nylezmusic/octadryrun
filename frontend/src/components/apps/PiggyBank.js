import { useApi } from "../../lib/live";
import { Pane, Spin, Empty } from "../os/ui";
import { timeAgo } from "../../lib/api";

export default function PiggyBank() {
  const { data, error } = useApi("/piggybank", ["task", "message"]);
  if (error) return <Empty>{error}</Empty>;
  if (!data) return <Spin />;
  const pct = data.budget ? Math.min(100, (data.total_tokens / data.budget) * 100) : 0;
  const max = Math.max(1, ...data.by_purpose.map((p) => p.tokens));
  return (
    <Pane className="space-y-5">
      <div className="grid gap-2 sm:grid-cols-3">
        <div className="card p-3"><div className="label">Tokens used (est.)</div><div className="font-display text-2xl font-bold text-white" data-testid="piggybank-total">{data.total_tokens.toLocaleString()}</div></div>
        <div className="card p-3"><div className="label">AI calls</div><div className="font-display text-2xl font-bold text-white">{data.calls}</div></div>
        <div className="card p-3"><div className="label">Budget</div><div className="font-display text-2xl font-bold text-white">{data.budget ? data.budget.toLocaleString() : "∞"}</div></div>
      </div>
      <div><div className="mb-1 flex justify-between text-xs text-violet-200/70"><span>Budget consumed</span><span className="mono">{pct.toFixed(2)}%</span></div><div className="h-2 rounded-full bg-violet-500/10"><div className="h-2 rounded-full bg-gradient-to-r from-violet-500 to-fuchsia-400" style={{ width: `${pct}%` }} /></div></div>
      <div><div className="label mb-2">By purpose</div>{data.by_purpose.map((p) => (
        <div key={p.purpose} className="mb-1.5 text-xs"><div className="flex justify-between text-violet-100/80"><span className="mono">{p.purpose}</span><span>{p.tokens.toLocaleString()} · {p.calls} calls</span></div><div className="mt-0.5 h-1 rounded bg-violet-500/10"><div className="h-1 rounded bg-violet-400" style={{ width: `${(p.tokens / max) * 100}%` }} /></div></div>
      ))}</div>
      <div><div className="label mb-2">By model</div>{data.by_model.map((m) => <div key={m.model} className="mono text-xs text-violet-100/80">{m.provider} / {m.model}: {m.tokens.toLocaleString()} tokens · {m.calls} calls</div>)}</div>
      <div><div className="label mb-2">Recent calls</div>{data.recent.map((r) => <div key={r.id} className="mono flex justify-between border-b border-violet-500/10 py-1 text-[10.5px] text-violet-200/70"><span>{timeAgo(r.ts)} · {r.purpose}</span><span>{r.input_tokens}+{r.output_tokens}</span></div>)}</div>
      <p className="text-[11px] text-amber-200/70">{data.note}</p>
    </Pane>
  );
}
