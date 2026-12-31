import { useEffect, useState } from 'react';
import { api, cached, type Catalogue } from '../lib/api';
import { useJob, useStored } from '../lib/hooks';
import { pct, tone } from '../lib/poke';
import { Button, Card, cx, Field, inputCls, JobPanel, Kpi, PageHeader, Select } from '../components/ui';

type Res = { games: number; winA: number; ci: [number, number]; bo: number; turns: number; ties: number; errors: string[]; log: string | null };
const AGENTS = ['pro', 'search', 'lite', 'lite_v1', 'greedy', 'random'].map(v => ({ value: v, label: v }));

function TeamInput({ label, value, onChange, cat }: { label: string; value: string; onChange: (v: string) => void; cat: Catalogue | null }) {
  return (
    <Card className="p-4 flex flex-col gap-2">
      <div className="flex items-center justify-between gap-2 flex-wrap"><h2 className="text-xl font-bold">{label}</h2>
        <Select id={label} value="" className="max-w-[300px]" options={[{ value: '', label: 'Fill from catalogue…' }, ...(cat?.teams || []).map(t => ({ value: t.id, label: `#${t.rank} ${t.name}` }))]}
          onChange={async id => { const t = cat?.teams.find(x => x.id === id); if (!t) return; const r = await api.post<{ paste: string }>('/api/paste/from-names', { names: [...t.core, ...t.roster.filter(x => !t.core.includes(x))].slice(0, 6) }); onChange(r.paste); }} />
      </div>
      <textarea aria-label={`${label} paste`} value={value} onChange={e => onChange(e.target.value)} spellCheck={false} className={cx(inputCls, 'h-56 py-2 font-mono text-[13px]')} placeholder="Showdown paste, 4–6 Pokémon" />
    </Card>
  );
}

export default function Simulator() {
  const [cat, setCat] = useState<Catalogue | null>(null);
  const [a, setA] = useStored('sim.a', '');
  const [b, setB] = useStored('sim.b', '');
  const [agentA, setAgentA] = useStored('sim.agentA', 'lite');
  const [agentB, setAgentB] = useStored('sim.agentB', 'lite');
  const [games, setGames] = useStored('sim.games', 100);
  const job = useJob<Res>();
  useEffect(() => { cached<Catalogue>('/api/catalogue').then(setCat).catch(() => {}); }, []);
  const r = job.result;
  return (
    <div>
      <PageHeader title="Batch simulator" sub="Play many AI-vs-AI games between two exact teams. Uses the light CPU budget (a few cores at low priority)." />
      <div className="grid lg:grid-cols-2 gap-4">
        <TeamInput label="Team A" value={a} onChange={setA} cat={cat} />
        <TeamInput label="Team B" value={b} onChange={setB} cat={cat} />
      </div>
      <div className="flex flex-wrap items-end gap-3 mt-4">
        <Field label="AI for A"><Select id="ag-a" value={agentA} onChange={setAgentA} options={AGENTS} /></Field>
        <Field label="AI for B"><Select id="ag-b" value={agentB} onChange={setAgentB} options={AGENTS} /></Field>
        <Field label="Games"><input type="number" min={10} max={2000} value={games} onChange={e => setGames(+e.target.value)} className={cx(inputCls, 'w-28')} /></Field>
        <Button kind="primary" size="lg" disabled={!a.trim() || !b.trim() || job.running} onClick={() => job.start('/api/sim', { teamA: a, teamB: b, games, agentA, agentB })}>Run</Button>
      </div>
      <div className="mt-4 flex flex-col gap-4">
        <JobPanel job={job.job} log={job.log} error={job.error} title="Simulating" />
        {r && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
            <Kpi label={`A game win (${r.games} games)`} value={pct(r.winA, 1)} tone={tone(r.winA, 0.55, 0.45)} />
            <Kpi label="95% interval" value={`${pct(r.ci[0])}–${pct(r.ci[1])}`} />
            <Kpi label="A wins a Bo5" value={pct(r.bo)} tone={tone(r.bo, 0.55, 0.45)} />
            <Kpi label="Average turns" value={r.turns.toFixed(1)} />
          </div>
        )}
        {r?.errors.length ? <div className="text-warn text-sm">{r.errors.join(' · ')}</div> : null}
      </div>
    </div>
  );
}
