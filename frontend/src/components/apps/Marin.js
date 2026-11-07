import { useEffect, useRef, useState } from "react";
import { Send, Mic, MicOff, Volume2, VolumeX, Plus, Trash2, Loader2, Network, MessagesSquare } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg, timeAgo } from "../../lib/api";
import { useApi } from "../../lib/live";
import { useAuth } from "../../context/Auth";

const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
const SUGGEST = [
  "Build a Python module with a function that validates IBAN numbers, with tests. Project iban-check",
  "Remember that my preferred stack is FastAPI + React",
  "Fetch https://example.com and summarise it",
  "Generate the native OS build kit for x86_64",
  "Create an image of a purple prism logo",
];

const Bubble = ({ m, openApp }) => {
  if (m.role === "system") return (
    <div className="mono my-2 flex items-center gap-2 rounded-lg border border-violet-500/20 bg-violet-500/5 px-3 py-1.5 text-[11px] text-violet-300/80" data-testid="marin-system-message">
      <Network size={12} /> <span className="flex-1">{m.content}</span>
      {m.task_id && <button className="underline" onClick={() => openApp("orchestra")}>view</button>}
    </div>
  );
  const me = m.role === "user";
  return (
    <div className={`my-2 flex ${me ? "justify-end" : "justify-start"}`}>
      <div className={`max-w-[85%] whitespace-pre-wrap rounded-2xl px-3.5 py-2.5 text-[13.5px] leading-relaxed ${me ? "rounded-br-sm bg-violet-600/80 text-white" : "rounded-bl-sm border border-violet-500/20 bg-white/[0.04] text-violet-50"}`} data-testid={me ? "marin-user-message" : "marin-reply-message"}>
        {!me && <div className="mono mb-1 text-[9.5px] font-semibold tracking-widest text-violet-300/70">MARIN{m.task_id ? " · TASK REPORT" : ""}</div>}
        {m.content}
      </div>
    </div>
  );
};

export default function Marin({ openApp }) {
  const { user } = useAuth();
  const [cid, setCid] = useState(localStorage.getItem("octa_cid") || null);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [listening, setListening] = useState(false);
  const [speak, setSpeak] = useState(false);
  const [side, setSide] = useState(window.innerWidth > 900);
  const convs = useApi("/marin/conversations", ["message"]);
  const msgs = useApi(cid ? `/marin/conversations/${cid}/messages` : null, ["message", "task"]);
  const end = useRef(null);
  const rec = useRef(null);
  const lastSpoken = useRef(null);

  useEffect(() => { cid ? localStorage.setItem("octa_cid", cid) : localStorage.removeItem("octa_cid"); }, [cid]);
  useEffect(() => { if (msgs.error) setCid(null); }, [msgs.error]);
  useEffect(() => {
    end.current?.scrollIntoView({ behavior: "smooth" });
    const last = msgs.data?.[msgs.data.length - 1];
    if (speak && last?.role === "marin" && last.id !== lastSpoken.current && window.speechSynthesis) {
      lastSpoken.current = last.id;
      window.speechSynthesis.cancel();
      window.speechSynthesis.speak(new SpeechSynthesisUtterance(last.content.slice(0, 600)));
    }
  }, [msgs.data, speak]);

  const send = async (msg) => {
    const m = (msg ?? text).trim();
    if (!m || busy) return;
    setBusy(true); setText("");
    try {
      const r = await api.post("/marin/chat", { message: m, conversation_id: cid });
      if (r.data.conversation_id !== cid) setCid(r.data.conversation_id); else msgs.reload();
      if (r.data.error) toast.error(r.data.reply);
    } catch (e) { toast.error(errMsg(e)); setText(m); }
    setBusy(false);
  };

  const toggleMic = () => {
    if (!SR) return;
    if (listening) return rec.current?.stop();
    const r = new SR();
    r.lang = navigator.language || "en-US";
    r.interimResults = true;
    r.onresult = (e) => setText(Array.from(e.results).map((x) => x[0].transcript).join(""));
    r.onend = () => setListening(false);
    r.onerror = (e) => { toast.error(`Voice: ${e.error}`); setListening(false); };
    rec.current = r; r.start(); setListening(true);
  };

  const remove = async (id) => { await api.delete(`/marin/conversations/${id}`); if (id === cid) setCid(null); convs.reload(); };

  return (
    <div className="relative flex h-full">
      {side && (
        <div className="absolute inset-y-0 left-0 z-10 flex w-56 shrink-0 flex-col border-r border-violet-500/15 bg-[#0d0619] md:static md:bg-black/20" data-testid="marin-conversations">
          <div className="p-2"><button className="btn w-full justify-center" onClick={() => setCid(null)} data-testid="marin-new-chat"><Plus size={13} /> New session</button></div>
          <div className="flex-1 overflow-y-auto px-2 pb-2 scroll-thin">
            {(convs.data || []).map((c) => (
              <div key={c.id} onClick={() => { setCid(c.id); if (window.innerWidth < 768) setSide(false); }} className={`group mb-1 cursor-pointer rounded-lg px-2.5 py-2 text-xs ${c.id === cid ? "bg-violet-500/20 text-white" : "text-violet-200/70 hover:bg-violet-500/10"}`} data-testid={`marin-conversation-${c.id}`}>
                <div className="flex items-center gap-1"><span className="flex-1 truncate">{c.title}</span>
                  <button className="opacity-0 group-hover:opacity-100" onClick={(e) => { e.stopPropagation(); remove(c.id); }} data-testid={`marin-delete-conversation-${c.id}`}><Trash2 size={12} /></button></div>
                <div className="mono text-[9.5px] text-violet-400/50">{timeAgo(c.updated_at)}</div>
              </div>
            ))}
          </div>
        </div>
      )}
      <div className="flex min-w-0 flex-1 flex-col">
        <div className="flex items-center gap-2 border-b border-violet-500/15 px-3 py-1.5">
          <button className="text-violet-300/70 hover:text-white" onClick={() => setSide(!side)} data-testid="marin-toggle-sidebar"><MessagesSquare size={15} /></button>
          <span className="mono flex-1 text-[10px] text-violet-400/60">ORCHA → MARIN → ORCHESTRA → AUTHORITY/GATEKEEPER → WORKER → DOC1 → MARIN</span>
          <button className={`btn !px-2 !py-1 ${speak ? "btn-primary" : ""}`} onClick={() => { setSpeak(!speak); window.speechSynthesis?.cancel(); }} disabled={!window.speechSynthesis} title="Speak MARIN replies (browser TTS)" data-testid="marin-speak-toggle">
            {speak ? <Volume2 size={13} /> : <VolumeX size={13} />}
          </button>
        </div>
        <div className="flex-1 overflow-y-auto px-4 py-2 scroll-thin" data-testid="marin-messages">
          {!cid && (
            <div className="py-6">
              <div className="font-display text-2xl font-bold text-white">Hello {user?.role === "orcha" ? "ORCHA" : user?.name}.</div>
              <p className="mt-1 text-sm text-violet-200/60">Tell me what to build, remember, read or document. I turn it into a task for ORCHESTRA — results come back here.</p>
              <div className="mt-5 grid gap-2">
                {SUGGEST.map((s, i) => <button key={s} className="card px-3 py-2 text-left text-xs text-violet-100/80" onClick={() => send(s)} data-testid={`marin-suggestion-${i}`}>{s}</button>)}
              </div>
            </div>
          )}
          {(msgs.data || []).map((m) => <Bubble key={m.id} m={m} openApp={openApp} />)}
          {busy && <div className="my-2 flex items-center gap-2 text-xs text-violet-300/70" data-testid="marin-thinking"><Loader2 size={13} className="animate-spin" /> MARIN is interpreting…</div>}
          <div ref={end} />
        </div>
        <form className="flex items-end gap-2 border-t border-violet-500/15 p-3" onSubmit={(e) => { e.preventDefault(); send(); }}>
          <button type="button" className={`btn !p-2.5 ${listening ? "btn-danger" : ""}`} onClick={toggleMic} disabled={!SR} title={SR ? "Voice input (browser speech recognition)" : "Speech recognition not supported in this browser"} data-testid="marin-voice-toggle">
            {listening ? <MicOff size={15} /> : <Mic size={15} />}
          </button>
          <textarea rows={1} className="field max-h-32 min-h-[40px] resize-none" placeholder={listening ? "Listening…" : "Message MARIN"} value={text} onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } }} data-testid="marin-chat-input" />
          <button className="btn btn-primary !p-2.5" disabled={busy || !text.trim()} data-testid="marin-send-button"><Send size={15} /></button>
        </form>
      </div>
    </div>
  );
}
