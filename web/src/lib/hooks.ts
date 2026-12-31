import { useCallback, useEffect, useRef, useState } from 'react';
import { api, cached, type Job } from './api';

/** Load a (cached) GET resource. */
export function useResource<T>(url: string | null, opts: { fresh?: boolean } = {}) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(!!url);
  const [tick, setTick] = useState(0);
  useEffect(() => {
    if (!url) { setData(null); setLoading(false); return; }
    let alive = true;
    setLoading(true); setError(null);
    (opts.fresh ? api.get<T>(url) : cached<T>(url))
      .then(d => { if (alive) { setData(d); setLoading(false); } })
      .catch(e => { if (alive) { setError(String(e.message || e)); setLoading(false); } });
    return () => { alive = false; };
  }, [url, tick]);
  return { data, error, loading, reload: () => setTick(t => t + 1), setData };
}

/** Start a background job on the API and follow its progress. */
export function useJob<T>() {
  const [job, setJob] = useState<Job<T> | null>(null);
  const [log, setLog] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const timer = useRef<number | null>(null);
  const stop = () => { if (timer.current) window.clearTimeout(timer.current); timer.current = null; };
  useEffect(() => stop, []);

  const start = useCallback(async (url: string, body: unknown) => {
    stop(); setJob(null); setLog([]); setError(null);
    try {
      const { job: id } = await api.post<{ job: string }>(url, body);
      let since = 0;
      const poll = async () => {
        try {
          const j = await api.get<Job<T>>(`/api/jobs/${id}?since=${since}`);
          since = j.log_len;
          if (j.log.length) setLog(l => [...l, ...j.log]);
          setJob(j);
          if (j.status === 'running') timer.current = window.setTimeout(poll, 600);
          else if (j.status === 'error') setError(j.error || 'failed');
        } catch (e: any) { setError(String(e.message || e)); }
      };
      poll();
    } catch (e: any) { setError(String(e.message || e)); }
  }, []);
  const running = job?.status === 'running' || (!!job === false && log.length === 0 && false);
  return { job, log, error, start, running, result: job?.status === 'done' ? job.result : null, reset: () => { stop(); setJob(null); setLog([]); setError(null); } };
}

/** Remember a value in localStorage (inputs remembered between visits). */
export function useStored<T>(key: string, initial: T) {
  const [v, setV] = useState<T>(() => {
    try { const s = localStorage.getItem(key); return s ? JSON.parse(s) as T : initial; } catch { return initial; }
  });
  useEffect(() => { try { localStorage.setItem(key, JSON.stringify(v)); } catch { /* quota */ } }, [key, v]);
  return [v, setV] as const;
}
