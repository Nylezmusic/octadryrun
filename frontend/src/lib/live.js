import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { api, errMsg, wsUrl } from "./api";

const LiveCtx = createContext({ subscribe: () => () => {}, connected: false });

export function LiveProvider({ children }) {
  const listeners = useRef(new Set());
  const [connected, setConnected] = useState(false);
  useEffect(() => {
    let ws, timer, alive = true;
    const connect = () => {
      ws = new WebSocket(wsUrl());
      ws.onopen = () => setConnected(true);
      ws.onmessage = (m) => {
        try {
          const ev = JSON.parse(m.data);
          listeners.current.forEach((fn) => fn(ev));
        } catch (_) {}
      };
      ws.onclose = () => {
        setConnected(false);
        if (alive) timer = setTimeout(connect, 3000);
      };
    };
    connect();
    return () => { alive = false; clearTimeout(timer); ws && ws.close(); };
  }, []);
  const subscribe = useCallback((fn) => {
    listeners.current.add(fn);
    return () => listeners.current.delete(fn);
  }, []);
  return <LiveCtx.Provider value={{ subscribe, connected }}>{children}</LiveCtx.Provider>;
}

export const useLiveStatus = () => useContext(LiveCtx).connected;

export function useLive(types, cb) {
  const { subscribe } = useContext(LiveCtx);
  const ref = useRef(cb);
  ref.current = cb;
  const key = types.join(",");
  useEffect(() => subscribe((ev) => { if (key.split(",").includes(ev.type)) ref.current(ev); }), [subscribe, key]);
}

export function useApi(path, types = []) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const timer = useRef(null);
  const reload = useCallback(async () => {
    if (!path) return setData(null);
    try {
      const r = await api.get(path);
      setData(r.data);
      setError(null);
    } catch (e) {
      setError(errMsg(e));
    }
  }, [path]);
  useEffect(() => { reload(); }, [reload]);
  const failed = useRef(false);
  failed.current = !!error;
  useLive(types, () => { if (failed.current) return; clearTimeout(timer.current); timer.current = setTimeout(reload, 250); });
  return { data, error, reload, loading: data === null && !error };
}
