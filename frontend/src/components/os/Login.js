import { useState } from "react";
import { Lock, ArrowRight, Loader2 } from "lucide-react";
import { useAuth } from "../../context/Auth";
import { errMsg } from "../../lib/api";
import { Particles } from "./Particles";

const BOOT = ["AUTHORITY ........ online", "GATEKEEPER ....... policy loaded", "VAULT ............ sealed (AES-256-GCM)", "ORCHESTRA ........ scheduler armed", "DOC1 ............. continuity ready"];

export default function Login() {
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const submit = async (e) => {
    e.preventDefault();
    setBusy(true); setErr("");
    try { await login(email, password); } catch (x) { setErr(errMsg(x)); setBusy(false); }
  };
  return (
    <div className="wallpaper relative flex h-screen w-full items-center overflow-hidden" data-testid="login-screen">
      <div className="grid-overlay absolute inset-0" />
      <Particles />
      <div className="relative z-10 mx-auto grid w-full max-w-6xl gap-12 px-6 md:grid-cols-[1.2fr_1fr] md:px-12">
        <div className="hidden flex-col justify-center md:flex">
          <div className="mb-8 flex items-center gap-4">
            <div className="prism-logo h-14 w-14" />
            <div>
              <div className="label">OCTA HYBRID OS · Experimental Build 1.0</div>
              <h1 className="font-display text-5xl font-extrabold tracking-tight text-white lg:text-6xl">OCTAVY PRISM</h1>
            </div>
          </div>
          <div className="mono space-y-1.5 text-xs text-violet-300/70">
            {BOOT.map((l, i) => <div key={l} className="boot-line" style={{ animationDelay: `${i * 0.12}s` }}>&gt; {l}</div>)}
          </div>
          <p className="mt-10 max-w-md text-sm leading-relaxed text-violet-200/60">ORCHA controls. MARIN communicates. ORCHESTRA coordinates. CODY builds. DOC1 remembers.</p>
        </div>
        <form onSubmit={submit} className="glass rounded-2xl p-8" data-testid="login-form">
          <div className="mb-6 flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-violet-500/15"><Lock size={18} className="text-violet-300" /></div>
            <div>
              <div className="font-display text-xl font-semibold text-white">Unlock as ORCHA</div>
              <div className="text-xs text-violet-300/60">Identity verified by AUTHORITY</div>
            </div>
          </div>
          <label className="label">Email</label>
          <input className="field mb-4 mt-1.5" data-testid="login-email-input" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="username" />
          <label className="label">Password</label>
          <input className="field mt-1.5" type="password" data-testid="login-password-input" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" />
          {err && <div className="mt-4 rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-300" data-testid="login-error">{err}</div>}
          <button className="btn btn-primary mt-6 w-full justify-center py-2.5 text-sm" disabled={busy} data-testid="login-screen-submit-button">
            {busy ? <Loader2 size={16} className="animate-spin" /> : <>Unlock desktop <ArrowRight size={15} /></>}
          </button>
          <p className="mt-5 text-[11px] leading-relaxed text-violet-300/40">5 failed attempts lock the account for 15 minutes. All attempts are written to the audit log.</p>
        </form>
      </div>
    </div>
  );
}
