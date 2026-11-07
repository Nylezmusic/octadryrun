import { useEffect, useState } from "react";
import { Folder, FileCode2, Save, Download, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { api, download, errMsg, timeAgo } from "../../lib/api";
import { useApi } from "../../lib/live";
import { Empty } from "../os/ui";

export default function Files() {
  const projects = useApi("/files/projects", ["task"]);
  const [proj, setProj] = useState(null);
  const files = useApi(proj ? `/files?project=${encodeURIComponent(proj)}` : null, ["task"]);
  const [fid, setFid] = useState(null);
  const [file, setFile] = useState(null);
  const [content, setContent] = useState("");
  useEffect(() => { if (!proj && projects.data?.length) setProj(projects.data[0].project); }, [projects.data, proj]);
  useEffect(() => { if (!fid) return setFile(null); api.get(`/files/${fid}`).then((r) => { setFile(r.data); setContent(r.data.content); }).catch(() => setFile(null)); }, [fid]);
  const save = async () => {
    try { const r = await api.put(`/files/${fid}`, { content }); toast.success(`Saved v${r.data.version}`); setFile({ ...file, content, version: r.data.version }); } catch (e) { toast.error(errMsg(e)); }
  };
  const del = async () => {
    try { const r = await api.post(`/files/projects/${proj}/delete`); toast.message(`Deletion task → ${r.data.status}. Approve it in Security Center.`); } catch (e) { toast.error(errMsg(e)); }
  };
  return (
    <div className="flex h-full flex-col md:flex-row">
      <div className="flex max-h-48 shrink-0 flex-col overflow-y-auto border-b border-violet-500/15 bg-black/20 p-2 scroll-thin md:max-h-none md:w-52 md:border-b-0 md:border-r">
        <div className="label px-1 pb-1">Projects</div>
        {(projects.data || []).length === 0 && <div className="px-1 text-xs text-violet-300/50">No projects yet. Ask MARIN or CODY to build something.</div>}
        {(projects.data || []).map((p) => (
          <button key={p.project} onClick={() => { setProj(p.project); setFid(null); }} className={`mb-0.5 flex items-center gap-2 rounded-lg px-2 py-1.5 text-left text-xs ${proj === p.project ? "bg-violet-500/20 text-white" : "text-violet-200/70 hover:bg-violet-500/10"}`} data-testid={`files-project-${p.project}`}>
            <Folder size={13} /> <span className="flex-1 truncate">{p.project}</span><span className="mono text-[10px] text-violet-400/50">{p.count}</span>
          </button>
        ))}
      </div>
      <div className="flex max-h-48 shrink-0 flex-col overflow-y-auto border-b border-violet-500/15 p-2 scroll-thin md:max-h-none md:w-56 md:border-b-0 md:border-r">
        {proj && <div className="mb-2 flex gap-1">
          <button className="btn !px-2 !py-1 !text-[11px]" onClick={() => download(`/files/projects/${proj}/zip`, `${proj}.zip`)} data-testid="files-download-zip"><Download size={12} /> ZIP</button>
          <button className="btn btn-danger !px-2 !py-1 !text-[11px]" onClick={del} data-testid="files-delete-project"><Trash2 size={12} /> Delete</button>
        </div>}
        {(files.data || []).map((f) => (
          <button key={f.id} onClick={() => setFid(f.id)} className={`mb-0.5 flex items-center gap-2 rounded-lg px-2 py-1.5 text-left text-xs ${fid === f.id ? "bg-violet-500/20 text-white" : "text-violet-200/70 hover:bg-violet-500/10"}`} data-testid={`files-file-${f.path}`}>
            <FileCode2 size={13} /> <span className="mono flex-1 truncate text-[11px]">{f.path}</span><span className="mono text-[9.5px] text-violet-400/50">v{f.version}</span>
          </button>
        ))}
      </div>
      <div className="flex min-h-0 min-w-0 flex-1 flex-col">
        {!file ? <Empty>Select a file to view or edit.</Empty> : (
          <>
            <div className="flex items-center gap-2 border-b border-violet-500/15 px-3 py-2">
              <span className="mono flex-1 truncate text-xs text-violet-100">{file.project}/{file.path}</span>
              <span className="mono text-[10px] text-violet-400/60">v{file.version} · {timeAgo(file.updated_at)}</span>
              <button className="btn btn-primary !px-2 !py-1 !text-[11px]" onClick={save} disabled={content === file.content} data-testid="files-save-button"><Save size={12} /> Save</button>
            </div>
            <textarea className="mono min-h-0 flex-1 resize-none bg-black/40 p-3 text-[12px] leading-relaxed text-violet-50 outline-none scroll-thin" spellCheck={false} value={content} onChange={(e) => setContent(e.target.value)} data-testid="files-editor" />
          </>
        )}
      </div>
    </div>
  );
}
