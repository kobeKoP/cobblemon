import { useState } from 'react';
import type { Entry } from '../lib/api';
import { useResource } from '../lib/hooks';
import { Card, cx, ErrorBox, Loading, PageHeader, Sprite } from '../components/ui';

type Strat = { id: string; name: string; plan: string; payoff: string; counters: string[]; members: Entry[]; count: number };

export default function Strategies() {
  const { data, error, loading } = useResource<Strat[]>('/api/strategies');
  const [open, setOpen] = useState<string | null>(null);
  if (loading) return <Loading />;
  if (error || !data) return <ErrorBox error={error} />;
  return (
    <div>
      <PageHeader title="Strategy library" sub="The archetypes the optimiser knows, with the Pokémon in this draft pool that can run them (most used first)." />
      <div className="grid gap-3 grid-cols-[repeat(auto-fill,minmax(min(100%,420px),1fr))]">
        {data.map(s => (
          <Card key={s.id} className="p-4 flex flex-col gap-2">
            <div className="flex items-center justify-between gap-2"><h2 className="text-lg font-bold">{s.name}</h2><span className="text-[12px] text-mute">{s.count} in pool</span></div>
            <p className="text-[14px]">{s.plan}</p>
            <p className="text-[13.5px] text-mute"><b className="text-ink">Needs:</b> {s.payoff}</p>
            <div className="flex flex-wrap gap-1.5"><b className="text-[13px]">Beaten by</b>{s.counters.map(c => <span key={c} className="text-[12px] bg-[#2a1517] text-[#ffb3ad] rounded-md px-2 py-0.5">{c}</span>)}</div>
            <div className={cx('flex flex-wrap', open !== s.id && 'max-h-[52px] overflow-hidden')}>
              {s.members.map(e => <span key={e.name} title={`${e.name} · ${e.points} pts`}><Sprite sprite={e.sprite} size={48} /></span>)}
            </div>
            {s.members.length > 8 && <button className="text-[13px] text-info self-start cursor-pointer min-h-8" onClick={() => setOpen(open === s.id ? null : s.id)}>{open === s.id ? 'Show less' : `Show all ${s.members.length}`}</button>}
          </Card>
        ))}
      </div>
    </div>
  );
}
