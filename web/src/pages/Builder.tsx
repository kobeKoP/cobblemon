import { motion } from 'framer-motion';
import { useEffect, useMemo, useState } from 'react';
import { api, cached, type Catalogue, type Comp, type Entry, type Meta, type Profile, type SetCard, type TeamPlan as TP } from '../lib/api';
import { useJob, useResource, useStored } from '../lib/hooks';
import { TYPES } from '../lib/poke';
import { Button, Card, cx, ErrorBox, inputCls, JobPanel, Loading, Meter, PageHeader, Segmented, Select, SetCardView, Sprite, Tabs, Thinking, TypeBadge } from '../components/ui';
import { CompCard, DraftTab, RolesTab, ThreatTab, WeakTab } from './TeamPlan';

type Check = { points: number; size: number; problems: string[]; sheet: SetCard[] };
type SortKey = 'points' | 'usage' | 'speed' | 'bst' | 'name';

export default function Builder() {
  const { data: pool } = useResource<Entry[]>('/api/pool');
  const { data: meta } = useResource<Meta>('/api/meta');
  const [roster, setRoster] = useStored<string[]>('builder.roster', []);
  const [q, setQ] = useState('');
  const [type, setType] = useState('any');
  const [sort, setSort] = useStored<SortKey>('builder.sort', 'points');
  const [maxPts, setMaxPts] = useState(0);
  const [check, setCheck] = useState<Check | null>(null);
  const [tab, setTab] = useStored('builder.tab', 'sheet');
  const [saved, setSaved] = useState<string | null>(null);

  // load my saved roster on first visit
  useEffect(() => { if (!roster.length) api.get<{ names: string[] }>('/api/my-roster').then(r => r.names.length && setRoster(r.names)).catch(() => {}); }, []);
  useEffect(() => {
    if (!roster.length) { setCheck(null); return; }
    const h = setTimeout(() => api.post<Check>('/api/roster/check', { names: roster }).then(setCheck).catch(() => {}), 200);
    return () => clearTimeout(h);
  }, [roster.join()]);

  const by = useMemo(() => new Map((pool || []).map(e => [e.name, e])), [pool]);
  const budget = meta?.budget ?? 90;
  const points = roster.reduce((s, n) => s + (by.get(n)?.points || 0), 0);
  const left = budget - points;
  const lines = new Set(roster.map(n => by.get(n)?.line));
  const rows = useMemo(() => {
    const s = q.toLowerCase();
    let r = (pool || []).filter(e => (!s || e.name.toLowerCase().includes(s)) && (type === 'any' || e.types.includes(type)) && (!maxPts || e.points <= maxPts));
    const key: Record<SortKey, (e: Entry) => number | string> = { points: e => -e.points, usage: e => -e.usage, speed: e => -e.stats.spe, bst: e => -e.bst, name: e => e.name };
    r = [...r].sort((a, b) => { const x = key[sort](a), y = key[sort](b); return x < y ? -1 : x > y ? 1 : 0; });
    return r;
  }, [pool, q, type, sort, maxPts]);

  if (!pool || !meta) return <Loading />;
  const add = (n: string) => setRoster(r => (r.includes(n) ? r.filter(x => x !== n) : [...r, n]));

  return (
    <div>
      <PageHeader title="Roster builder" sub={`Draft ${meta.rosterMin}–${meta.rosterMax} Pokémon for ${budget} points. One per evolution line; at most ${meta.maxMega} Mega per battle.`}
        right={<LoadMenu onLoad={setRoster} />} />

      {/* tray */}
      <Card className="p-4 mb-5 sticky top-0 md:top-2 z-10 shadow-[0_10px_30px_-10px_rgba(0,0,0,.6)]">
        <div className="flex flex-wrap items-center gap-4">
          <div className="min-w-[180px]">
            <div className="flex items-baseline gap-2"><span className={cx('text-[28px] font-extrabold', left < 0 ? 'text-bad' : 'text-ink')}>{points}</span><span className="text-mute">/ {budget} pts</span></div>
            <Meter value={points / budget} color={left < 0 ? '#ff5d52' : '#ef4136'} className="mt-1" />
            <div className="text-[12px] text-mute mt-1">{roster.length} Pokémon · {left >= 0 ? `${left} left` : `${-left} over`}</div>
          </div>
          <div className="flex-1 flex flex-wrap gap-1">
            {roster.map(n => { const e = by.get(n); return e ? (
              <motion.button layout key={n} onClick={() => add(n)} title={`Remove ${n}`} className="flex flex-col items-center w-[66px] rounded-xl hover:bg-raise cursor-pointer py-1">
                <Sprite sprite={e.sprite} size={48} /><span className="text-[11px] truncate w-full text-center">{n}</span><span className="text-[10px] text-dim">{e.points}</span>
              </motion.button>) : null; })}
            {!roster.length && <div className="text-mute text-sm self-center">Click Pokémon below to add them.</div>}
          </div>
          <div className="flex flex-col gap-2">
            <Button kind="primary" size="sm" disabled={!roster.length || !!check?.problems.length}
              onClick={async () => { await api.put('/api/my-roster', { names: roster }); setSaved('Saved as my roster'); setTimeout(() => setSaved(null), 1800); }}>{saved || 'Save as my roster'}</Button>
            <Button size="sm" kind="quiet" disabled={!roster.length} onClick={() => setRoster([])}>Clear</Button>
          </div>
        </div>
        {check && check.problems.length > 0 && <div className="mt-2 flex flex-wrap gap-2">{check.problems.map(p => <span key={p} className="text-[12.5px] bg-[#3a2a12] text-warn rounded-md px-2 py-0.5">{p}</span>)}</div>}
        {check && !check.problems.length && roster.length >= meta.rosterMin && <div className="mt-2 text-[12.5px] text-good">Legal roster.</div>}
      </Card>

      <div className="grid xl:grid-cols-[minmax(0,1fr)_minmax(0,1fr)] gap-6">
        {/* pool */}
        <div>
          <div className="flex flex-wrap gap-2 mb-3">
            <input aria-label="search pool" value={q} onChange={e => setQ(e.target.value)} placeholder="Search…" className={cx(inputCls, 'flex-1 min-w-[150px]')} />
            <Select id="type" value={type} onChange={setType} options={[{ value: 'any', label: 'Any type' }, ...TYPES.map(t => ({ value: t, label: t }))]} />
            <Select id="maxpts" value={maxPts} onChange={setMaxPts} options={[{ value: 0, label: 'Any cost' }, ...[20, 15, 12, 10, 8, 6, 4, 2].map(v => ({ value: v, label: `≤ ${v} pts` }))]} />
          </div>
          <Segmented value={sort} onChange={setSort} className="mb-3" options={[{ value: 'points', label: 'Cost' }, { value: 'usage', label: 'Usage' }, { value: 'speed', label: 'Speed' }, { value: 'bst', label: 'BST' }, { value: 'name', label: 'A–Z' }]} />
          <div className="flex flex-col gap-1 max-h-[900px] overflow-auto pr-1">
            {rows.slice(0, 200).map(e => {
              const inR = roster.includes(e.name);
              const clash = !inR && lines.has(e.line);
              const pricey = !inR && e.points > left;
              return (
                <button key={e.name} onClick={() => add(e.name)} disabled={clash}
                  className={cx('flex items-center gap-2 rounded-xl px-2 py-1 text-left cursor-pointer border transition-colors',
                    inR ? 'bg-raise border-accent/50' : 'border-transparent hover:bg-panel2', clash && 'opacity-35 cursor-not-allowed')}
                  title={clash ? 'Same evolution line already in your roster' : ''}>
                  <Sprite sprite={e.sprite} size={42} />
                  <div className="flex-1 min-w-0"><div className="font-semibold truncate">{e.name}{e.mega && <span className="ml-1.5 text-[10px] text-[#cdb6ff] font-bold">MEGA</span>}</div>
                    <div className="flex gap-1">{e.types.map(t => <TypeBadge key={t} type={t} small />)}</div></div>
                  <div className="hidden sm:block text-[12px] text-mute w-28 text-right">{e.stats.spe} Spe · BST {e.bst}</div>
                  <div className="w-14 text-right text-[12px] text-mute">{e.usage >= 0.5 ? `${e.usage.toFixed(0)}% use` : ''}</div>
                  <div className={cx('w-12 text-right font-bold', pricey ? 'text-bad' : '')}>{e.points}</div>
                </button>
              );
            })}
          </div>
        </div>
        {/* analysis */}
        <div>
          {roster.length ? <Analysis roster={roster} by={by} sheet={check?.sheet || []} tab={tab} setTab={setTab} /> : <Card className="p-6 text-mute">The team sheet, best 4s, weaknesses, threats and draft plan for your roster show up here.</Card>}
        </div>
      </div>
    </div>
  );
}

function LoadMenu({ onLoad }: { onLoad: (n: string[]) => void }) {
  const [cat, setCat] = useState<Catalogue | null>(null);
  const [saved, setSaved] = useState<{ name: string; names: string[] }[]>([]);
  useEffect(() => { cached<Catalogue>('/api/catalogue').then(setCat).catch(() => {}); api.get<typeof saved>('/api/saved-rosters').then(setSaved).catch(() => {}); }, []);
  const opts = [{ value: '', label: 'Load a roster…' },
    ...(cat?.teams || []).map(t => ({ value: 'c:' + t.id, label: `#${t.rank} ${t.name}` })),
    ...saved.map((s, i) => ({ value: 's:' + i, label: `Saved: ${s.name}` }))];
  return <Select id="load" value="" options={opts} className="min-w-[280px]" onChange={v => {
    if (v.startsWith('c:')) onLoad(cat!.teams.find(t => t.id === v.slice(2))!.roster);
    if (v.startsWith('s:')) onLoad(saved[+v.slice(2)].names);
  }} />;
}

function Analysis({ roster, by, sheet, tab, setTab }: { roster: string[]; by: Map<string, Entry>; sheet: SetCard[]; tab: string; setTab: (t: string) => void }) {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [comps, setComps] = useState<Comp[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const simJob = useJob<{ comps: Comp[] }>();
  const key = roster.join();
  useEffect(() => { setProfile(null); setComps(null); simJob.reset(); }, [key]);
  useEffect(() => {
    if (tab === 'sheet' || tab === 'draft' || roster.length < 4) return;
    setErr(null);
    if ((tab === 'weak' || tab === 'threats' || tab === 'roles') && !profile) {
      setBusy(true);
      api.post<Profile>('/api/roster/profile', { names: roster }).then(p => { setProfile(p); setBusy(false); }).catch(e => { setErr(e.message); setBusy(false); });
    }
    if (tab === 'comps' && !comps) {
      setBusy(true);
      api.post<{ comps: Comp[] }>('/api/roster/compositions', { names: roster }).then(r => { setComps(r.comps); setBusy(false); }).catch(e => { setErr(e.message); setBusy(false); });
    }
  }, [tab, key, profile, comps]);
  useEffect(() => { if (simJob.result) setComps(simJob.result.comps); }, [simJob.result]);
  const pseudo = profile ? ({ ...profile, roster, core: [], leads: [] } as unknown as TP) : null;
  return (
    <div>
      <Tabs value={tab} onChange={setTab} tabs={[{ id: 'sheet', label: 'Sets' }, { id: 'comps', label: 'Best 4s' }, { id: 'roles', label: 'Roles' }, { id: 'weak', label: 'Weaknesses' }, { id: 'threats', label: 'Threats' }, { id: 'draft', label: 'Draft plan' }]} />
      <div className="pt-4">
        <ErrorBox error={err} />
        {busy && <Thinking label="analysing" />}
        {tab === 'sheet' && <div className="grid gap-3 grid-cols-[repeat(auto-fill,minmax(min(100%,240px),1fr))]">{sheet.map(s => <SetCardView key={s.name} s={s} />)}</div>}
        {tab === 'comps' && comps && (
          <div className="flex flex-col gap-3">
            <div className="flex flex-wrap items-center gap-3">
              <p className="text-mute text-sm flex-1">Ranked by a fast damage-calc score. Simulate to confirm with real games against the top catalogue teams.</p>
              <Button size="sm" kind="primary" disabled={simJob.running} onClick={() => simJob.start('/api/roster/simulate-compositions', { names: roster, comps, games: 20 })}>Simulate these</Button>
            </div>
            <JobPanel job={simJob.job} log={simJob.log} error={simJob.error} title="Simulating compositions" />
            {comps.map((c, i) => <CompCard key={c.members.join()} c={c} byName={by} rank={i + 1} />)}
          </div>
        )}
        {roster.length < 4 && tab !== 'sheet' && <p className="text-mute">Add at least 4 Pokémon.</p>}
        {tab === 'roles' && pseudo && <RolesTab t={pseudo} />}
        {tab === 'weak' && pseudo && <WeakTab t={pseudo} />}
        {tab === 'threats' && pseudo && <ThreatTab t={pseudo} />}
        {tab === 'draft' && roster.length >= 4 && <DraftTab names={roster} core={[]} seat={1} />}
      </div>
    </div>
  );
}
