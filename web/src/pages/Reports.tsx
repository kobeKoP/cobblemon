import { useState } from 'react';
import { useResource, useStored } from '../lib/hooks';
import { Card, cx, ErrorBox, Loading, Markdown, PageHeader } from '../components/ui';

type R = { file: string; title: string; stamp: string };
const when = (s: string) => { const m = /^(\d{4})(\d{2})(\d{2})_(\d{2})(\d{2})$/.exec(s); return m ? `${m[3]}/${m[2]} ${m[4]}:${m[5]}` : s; };

export default function Reports() {
  const { data, error, loading } = useResource<R[]>('/api/reports', { fresh: true });
  const [sel, setSel] = useStored<string | null>('reports.sel', null);
  const [q, setQ] = useState('');
  const cur = sel && data?.some(r => r.file === sel) ? sel : data?.[0]?.file ?? null;
  const { data: doc, loading: l2 } = useResource<{ markdown: string }>(cur ? `/api/reports/${encodeURIComponent(cur)}` : null);
  if (loading) return <Loading />;
  if (error || !data) return <ErrorBox error={error} />;
  const shown = data.filter(r => r.title.toLowerCase().includes(q.toLowerCase()));
  return (
    <div>
      <PageHeader title="Reports" sub="Everything the simulations wrote down: optimiser runs, catalogues, opponent plans, AI audits." />
      <div className="grid lg:grid-cols-[300px_minmax(0,1fr)] gap-5">
        <div className="flex flex-col gap-1">
          <input aria-label="filter reports" value={q} onChange={e => setQ(e.target.value)} placeholder="Filter…" className="h-11 bg-panel2 border border-line rounded-xl px-3 mb-2 outline-none focus:border-accent2" />
          {shown.map(r => (
            <button key={r.file} onClick={() => setSel(r.file)} className={cx('text-left rounded-xl px-3 py-2 cursor-pointer', r.file === cur ? 'bg-raise' : 'hover:bg-panel2')}>
              <div className="font-semibold capitalize truncate">{r.title}</div><div className="text-[12px] text-dim">{when(r.stamp)}</div>
            </button>
          ))}
        </div>
        <Card className="p-6 min-h-[300px]">{l2 ? <Loading /> : doc ? <Markdown text={doc.markdown} /> : <span className="text-mute">No report selected.</span>}</Card>
      </div>
    </div>
  );
}
