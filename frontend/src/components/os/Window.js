import { Minus, Square, X, Copy } from "lucide-react";

export const Window = ({ win, app, focused, mobile, onFocus, onClose, onMin, onMax, onChange, children }) => {
  const Icon = app.icon;
  const full = mobile || win.max;
  const track = (e, apply) => {
    if (full) return;
    e.preventDefault();
    onFocus();
    const sx = e.clientX, sy = e.clientY, o = { ...win };
    const mv = (ev) => onChange(apply(o, ev.clientX - sx, ev.clientY - sy));
    const up = () => { window.removeEventListener("pointermove", mv); window.removeEventListener("pointerup", up); };
    window.addEventListener("pointermove", mv);
    window.addEventListener("pointerup", up);
  };
  const drag = (e) => track(e, (o, dx, dy) => ({ x: Math.max(-o.w + 120, o.x + dx), y: Math.max(0, Math.min(window.innerHeight - 100, o.y + dy)) }));
  const resize = (e) => { e.stopPropagation(); track(e, (o, dx, dy) => ({ w: Math.max(380, o.w + dx), h: Math.max(280, o.h + dy) })); };
  const style = full ? { left: 0, top: 0, right: 0, bottom: 56, zIndex: win.z } : { left: win.x, top: win.y, width: win.w, height: win.h, zIndex: win.z };
  return (
    <div className={`glass win absolute flex flex-col overflow-hidden ${full ? "" : "rounded-xl"} ${focused ? "focused" : ""}`}
      style={{ ...style, display: win.min ? "none" : "flex" }} onPointerDown={onFocus} data-testid={`window-${app.key}`}>
      <div className="win-head flex h-10 shrink-0 select-none items-center justify-between px-3" onPointerDown={drag} onDoubleClick={onMax} data-testid={`window-header-${app.key}`}>
        <div className="flex items-center gap-2 text-[13px] font-semibold text-violet-100">
          <Icon size={15} className="text-violet-300" />
          <span className="font-display tracking-wide">{app.title}</span>
          <span className="mono hidden text-[10px] text-violet-400/50 sm:inline">{app.component}</span>
        </div>
        <div className="flex items-center gap-1" onPointerDown={(e) => e.stopPropagation()}>
          <button className="rounded-md p-1.5 text-violet-300/70 hover:bg-violet-500/20 hover:text-white" onClick={onMin} data-testid={`window-minimize-${app.key}`} aria-label="Minimize"><Minus size={14} /></button>
          {!mobile && <button className="rounded-md p-1.5 text-violet-300/70 hover:bg-violet-500/20 hover:text-white" onClick={onMax} data-testid={`window-maximize-${app.key}`} aria-label="Maximize">{win.max ? <Copy size={12} /> : <Square size={12} />}</button>}
          <button className="rounded-md p-1.5 text-violet-300/70 hover:bg-rose-500/30 hover:text-white" onClick={onClose} data-testid={`window-close-${app.key}`} aria-label="Close"><X size={14} /></button>
        </div>
      </div>
      <div className="relative min-h-0 flex-1 overflow-hidden">{children}</div>
      {!full && <div className="absolute bottom-0 right-0 h-4 w-4 cursor-se-resize" style={{ touchAction: "none" }} onPointerDown={resize} data-testid={`window-resize-${app.key}`}>
        <svg viewBox="0 0 10 10" className="h-full w-full p-0.5 text-violet-400/50"><path d="M9 3L3 9M9 6L6 9" stroke="currentColor" strokeWidth="1.2" /></svg>
      </div>}
    </div>
  );
};
