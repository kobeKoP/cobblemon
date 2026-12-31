import { motion } from 'framer-motion';
import { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { api, type DraftPlan, type Entry, type TeamPlan as TP, type Comp } from '../lib/api';
import { useResource, useStored } from '../lib/hooks';
import { pct, STATUS_COLOR, tone, TYPE_COLORS, typeText } from '../lib/poke';
import { Button, Card, cx, ErrorBox, Kpi, Loading, Markdown, Meter, Segmented, SetCardView, Sprite, Tabs, Thinking, Toggle, TypeBadge } from '../components/ui';
import { IconBack } from '../components/icons';

const TABS = [
  { id: 'sheet', label: 'Team sheet' }, { id: 'plan', label: 'Game plan' }, { id: 'roles', label: 'Abilities & roles' },
  { id: 'weak', label: 'Weaknesses & speed' }, { id: 'threats', label: 'Threats' }, { id: 'draft', label: 'Draft plan' },
  { id: 'evidence', label: 'Evidence' },
];

export default function TeamPlan() {
  const { id } = useParams();
  const { data: t, error, loading } = useResource<TP>(`/api/team/${id}`);
  const [tab, setTab] = useStored('plan.tab', 'sheet');
  const [saved, setSaved] = useState(false);
  const nav = useNavigate();
  if (loading) return <Loading what="building the team plan" />;
  if (error || !t) return <ErrorBox error={error || 'not found'} />;
  const byName = new Map(t.members.map(m => [m.name, m]));
  const core = t.core.map(n => byName.get(n)!).filter(Boolean);
  const n = t.roster.length;
  return (
    <div>
      <Link to="/" className="inline-flex items-center gap-1 text-mute hover:text-ink text-sm mb-3"><IconBack /> All teams</Link>
      <div className="flex flex-col lg:flex-row gap-6 lg:items-end mb-5">
        <div className="flex-1 min-w-0">
          <div className="text-accent2 font-bold text-sm">#{t.rank}{t.finalist ? '' : ' · screened only'} · {t.style}</div>
          <h1 className="text-[34px] sm:text-[44px] font-extrabold leading-[1.05] mt-1">{t.name}</h1>
          <p className="text-mute mt-2 text-[16px] max-w-2xl">{t.one_liner}</p>
          <div className="flex flex-wrap gap-2 mt-4">
            <Button kind="primary" onClick={() => nav(`/battle?me=${t.id}`)}>Battle with this team</Button>
            <Button onClick={async () => { await api.put('/api/my-roster', { names: t.roster }); setSaved(true); }}>{saved ? 'Saved as my roster' : 'Use as my roster'}</Button>
          </div>
        </div>
        <div className="flex items-end">{core.map((m, i) => <Sprite key={m.name} sprite={m.sprite} size={i < 2 ? 120 : 100} title={m.name} />)}</div>
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 mb-6">
        <Kpi label="Elo" value={(t.elo ?? t.screen_elo)?.toFixed(0) ?? '–'} />
        <Kpi label="Game win vs top teams" value={pct(t.win)} tone={tone(t.win, 0.55, 0.45)} hint={t.win_ci ? `95% CI ${pct(t.win_ci[0])}–${pct(t.win_ci[1])}, ${t.games} games` : undefined} />
        <Kpi label="vs bot-drafted field" value={pct(t.field_win)} tone={tone(t.field_win, 0.6, 0.5)} hint={t.field_ci ? `95% CI ${pct(t.field_ci[0])}–${pct(t.field_ci[1])}` : undefined} />
        <Kpi label="Bo5 vs field" value={pct(t.field_bo5)} tone={tone(t.field_bo5, 0.6, 0.5)} />
        <Kpi label={`Draftable from seat ${t.seat}`} value={`${t.draft_expected?.toFixed(1) ?? '–'}/${n}`} tone={tone((t.draft_expected ?? 0) / n, 0.85, 0.65)} />
      </div>
      <Tabs tabs={TABS} value={tab} onChange={setTab} />
      <div className="pt-6">
        {tab === 'sheet' && <SheetTab t={t} />}
        {tab === 'plan' && <PlanTab t={t} byName={byName} />}
        {tab === 'roles' && <RolesTab t={t} />}
        {tab === 'weak' && <WeakTab t={t} />}
        {tab === 'threats' && <ThreatTab t={t} />}
        {tab === 'draft' && <DraftTab names={t.roster} core={t.core} seat={t.seat || 1} />}
        {tab === 'evidence' && <EvidenceTab t={t} />}
      </div>
    </div>
  );
}

export function SheetTab({ t }: { t: TP }) {
  const [copied, setCopied] = useState(false);
  return (
    <div>
      <p className="text-mute text-sm mb-4">Sets from high-rated ladder usage; items resolved so none repeats (item clause). Purple border = Mega. Hover a move or ability for what it does.</p>
      <div className="grid gap-3 grid-cols-[repeat(auto-fill,minmax(min(100%,250px),1fr))]">
        {t.sheet.map(s => <SetCardView key={s.name} s={s} highlight={t.core.includes(s.name)} badge={t.leads.includes(s.name) ? <span className="text-[11px] text-accent2 font-semibold ml-1">LEAD</span> : null} />)}
      </div>
      <div className="mt-5 flex gap-2">
        <Button size="sm" onClick={() => { navigator.clipboard.writeText(t.paste); setCopied(true); setTimeout(() => setCopied(false), 1500); }}>
          {copied ? 'Copied' : 'Copy Showdown / Cobblemon paste'}
        </Button>
      </div>
    </div>
  );
}

export function CompCard({ c, byName, rank }: { c: Comp; byName: Map<string, Entry>; rank: number }) {
  const order = [...c.leads, ...c.members.filter(m => !c.leads.includes(m))];
  return (
    <Card className="p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 flex-wrap">
          <span className="text-accent font-extrabold text-xl">#{rank}</span>
          {c.archetypes.map(a => <span key={a} className="text-[12px] px-2 py-0.5 rounded-md bg-[#2a1d36] text-[#cdb6ff]">{a}</span>)}
          {c.roles.map(r => <span key={r} className="text-[12px] px-2 py-0.5 rounded-md bg-raise text-mute">{r}</span>)}
        </div>
        {c.sim_win !== null && c.sim_win !== undefined ? (
          <div className="text-right"><div className={cx('font-extrabold text-xl', tone(c.sim_win, 0.55, 0.45))}>{pct(c.sim_win)}</div>
            <div className="text-[11px] text-dim">sim win{c.sim_ci ? ` · ${pct(c.sim_ci[0])}–${pct(c.sim_ci[1])}` : ''} · {c.games} games</div></div>
        ) : <div className="text-[12px] text-dim">score {c.score.toFixed(2)}</div>}
      </div>
      <div className="flex gap-2 mt-3 flex-wrap">
        {order.map(n => {
          const e = byName.get(n);
          const lead = c.leads.includes(n);
          return (
            <div key={n} className={cx('rounded-xl px-2 pt-1 pb-2 text-center w-[100px]', lead ? 'bg-[#2d1a1a] ring-1 ring-accent/50' : 'bg-panel2')}>
              {e && <Sprite sprite={e.sprite} size={72} className="mx-auto" />}
              <div className="text-[12.5px] font-semibold truncate">{n}</div>
              <div className={cx('text-[10.5px] font-bold', lead ? 'text-accent2' : 'text-dim')}>{lead ? 'LEAD' : 'BACK'}</div>
            </div>
          );
        })}
      </div>
      {c.per_opp && Object.keys(c.per_opp).length > 0 && (
        <div className="flex flex-wrap gap-1.5 mt-3">{Object.entries(c.per_opp).map(([k, v]) => <span key={k} className="text-[12px] bg-raise rounded-md px-2 py-0.5">{k}: <b className={tone(v, 0.55, 0.45)}>{pct(v)}</b></span>)}</div>
      )}
    </Card>
  );
}

function PlanTab({ t, byName }: { t: TP; byName: Map<string, Entry> }) {
  const bench = t.sheet.filter(s => !t.core.includes(s.name));
  return (
    <div className="grid lg:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)] gap-6">
      <div className="flex flex-col gap-3">
        <h2 className="text-xl font-bold">Best 4 to play</h2>
        <p className="text-mute text-sm -mt-2">Simulated games of exactly these 4 against the other top teams. Leads highlighted.</p>
        {t.comps.map((c, i) => <CompCard key={i} c={c} byName={byName} rank={i + 1} />)}
        <h2 className="text-xl font-bold mt-4">Bench: when to bring them</h2>
        <div className="grid sm:grid-cols-2 gap-2">
          {bench.map(s => (
            <div key={s.name} className="flex items-center gap-2 bg-panel border border-line rounded-xl p-2">
              <Sprite sprite={s.sprite} size={48} /><div className="min-w-0"><div className="font-semibold">{s.name}</div><div className="text-[12px] text-mute truncate">{s.roles.join(' · ')}</div></div>
            </div>
          ))}
        </div>
      </div>
      <div className="flex flex-col gap-3">
        <Card className="p-5 border-accent/40">
          <h2 className="text-xl font-bold mb-2">Turn 1</h2>
          <ul className="flex flex-col gap-2 text-[15px]">{t.turnOne.map((x, i) => <li key={i} className="flex gap-2"><span className="text-accent font-bold">{i + 1}</span><div><Markdown text={x} /></div></li>)}</ul>
        </Card>
        {t.plans.map(p => (
          <Card key={p.name} className="p-5">
            <h3 className="font-bold text-lg">{p.name}</h3>
            <div className="text-[12px] text-mute mb-2">{p.members.join(', ')}</div>
            <p className="text-[14.5px]"><b>Plan.</b> {p.plan}</p>
            <p className="text-[14.5px] mt-2"><b>Needs.</b> {p.payoff}</p>
            <div className="mt-2 flex flex-wrap gap-1.5"><b className="text-[14.5px] mr-1">Beaten by</b>{p.counters.map(c => <span key={c} className="text-[12px] bg-[#2a1517] text-[#ffb3ad] rounded-md px-2 py-0.5">{c}</span>)}</div>
          </Card>
        ))}
      </div>
    </div>
  );
}

export function RolesTab({ t }: { t: TP }) {
  const counts = useMemo(() => {
    const m = new Map<string, number>();
    t.sheet.forEach(s => s.roles.forEach(r => m.set(r, (m.get(r) || 0) + 1)));
    return [...m.entries()].sort((a, b) => b[1] - a[1]);
  }, [t]);
  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap gap-2">{counts.map(([r, n]) => <span key={r} className="bg-raise rounded-lg px-3 py-1.5 text-sm"><b>{r}</b> <span className="text-mute">×{n}</span></span>)}</div>
      <div className="overflow-x-auto">
        <table className="w-full text-[14px]">
          <thead><tr className="text-mute text-left border-b border-line"><th className="py-2 pr-3 font-medium">Pokémon</th><th className="pr-3 font-medium">Ability</th><th className="pr-3 font-medium">Item</th><th className="pr-3 font-medium">Roles</th><th className="font-medium text-right">Speed</th></tr></thead>
          <tbody>
            {t.sheet.map(s => (
              <tr key={s.name} className="border-b border-line/60 align-top">
                <td className="py-2 pr-3"><div className="flex items-center gap-2"><Sprite sprite={s.sprite} size={40} /><b>{s.name}</b></div></td>
                <td className="py-2 pr-3"><b>{s.ability}</b><div className="text-[12.5px] text-mute max-w-[320px]">{s.abilityDesc}</div></td>
                <td className="py-2 pr-3"><b>{s.item}</b><div className="text-[12.5px] text-mute max-w-[260px]">{s.itemDesc}</div></td>
                <td className="py-2 pr-3"><div className="flex flex-wrap gap-1">{s.roles.map(r => <span key={r} className="text-[12px] bg-raise rounded-md px-1.5 py-0.5">{r}</span>)}</div></td>
                <td className="py-2 text-right font-semibold">{s.speed}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function multCell(m: number) {
  const map: Record<string, [string, string]> = { '0': ['#4b5262', '0'], '0.25': ['#1f7a45', '¼'], '0.5': ['#2f9e5c', '½'], '1': ['transparent', ''], '2': ['#c4473c', '2'], '4': ['#ff3b30', '4'] };
  return map[String(m)] || (m > 1 ? ['#c4473c', String(m)] : ['#2f9e5c', String(m)]);
}

export function WeakTab({ t }: { t: TP }) {
  const [mode, setMode] = useState<'normal' | 'tailwind' | 'trickroom'>('normal');
  const holes = [...t.typeChart].sort((a, b) => (b.weak - b.resist - b.immune) - (a.weak - a.resist - a.immune)).slice(0, 3);
  const rows = [...t.sheet.map(s => ({ name: s.name, spe: s.speed, ours: true, sprite: s.sprite })),
    ...t.threats.slice(0, 6).map(x => ({ name: x.entry.name, spe: x.speed, ours: false, sprite: x.entry.sprite }))]
    .map(r => ({ ...r, eff: r.spe * (mode === 'tailwind' && r.ours ? 2 : 1) }))
    .sort((a, b) => (mode === 'trickroom' ? a.eff - b.eff : b.eff - a.eff));
  const max = Math.max(...rows.map(r => r.eff));
  return (
    <div className="flex flex-col gap-8">
      <div>
        <h2 className="text-xl font-bold">Most dangerous attacking types</h2>
        <div className="flex flex-wrap gap-3 mt-3">
          {holes.map(h => (
            <div key={h.type} className="bg-panel border border-line rounded-xl px-4 py-3">
              <TypeBadge type={h.type} /><div className="mt-1 text-sm"><b className="text-bad">{h.weak} weak</b> · <span className="text-good">{h.resist + h.immune} resist</span></div>
            </div>
          ))}
          <div className="bg-panel border border-line rounded-xl px-4 py-3 text-sm max-w-sm">
            <div className="font-semibold">Coverage gaps</div>
            <div className="text-mute">{t.coverageGaps.length ? t.coverageGaps.join(', ') + ': nobody hits these super-effectively' : 'None: every type is hit super-effectively by someone.'}</div>
          </div>
        </div>
      </div>
      <div>
        <h2 className="text-xl font-bold mb-1">Type chart (damage taken)</h2>
        <p className="text-mute text-sm mb-3">Abilities like Levitate and Flash Fire included; Megas in Mega form.</p>
        <div className="overflow-x-auto">
          <table className="text-[12.5px] border-separate border-spacing-0.5">
            <thead><tr><th />{t.typeChart.map(r => <th key={r.type} className="p-0"><div className="w-9 h-7 rounded grid place-items-center text-[10px] font-bold" style={{ background: TYPE_COLORS[r.type], color: typeText(r.type) }}>{r.type.slice(0, 3).toUpperCase()}</div></th>)}</tr></thead>
            <tbody>
              {t.sheet.map((s, j) => (
                <tr key={s.name}>
                  <td className="pr-2 whitespace-nowrap font-semibold">{s.name}</td>
                  {t.typeChart.map(r => { const [bg, lab] = multCell(r.mult[j]); return <td key={r.type} className="w-9 h-7 text-center rounded font-bold" style={{ background: bg === 'transparent' ? '#1d222b' : bg }}>{lab}</td>; })}
                </tr>
              ))}
              <tr><td className="pr-2 text-mute">weak / resist</td>{t.typeChart.map(r => <td key={r.type} className={cx('text-center font-bold', r.weak - r.resist - r.immune >= 2 ? 'text-bad' : r.weak - r.resist - r.immune <= -2 ? 'text-good' : 'text-mute')}>{r.weak}/{r.resist + r.immune}</td>)}</tr>
            </tbody>
          </table>
        </div>
      </div>
      <div>
        <div className="flex flex-wrap items-center gap-3 mb-3">
          <h2 className="text-xl font-bold">Speed tiers</h2>
          <Segmented value={mode} onChange={setMode} options={[{ value: 'normal', label: 'Normal' }, { value: 'tailwind', label: 'Our Tailwind' }, { value: 'trickroom', label: 'Trick Room' }]} />
        </div>
        <div className="flex flex-col gap-1 max-w-3xl">
          {rows.map(r => (
            <motion.div layout key={r.name + r.ours} className="flex items-center gap-2" transition={{ duration: 0.3 }}>
              <Sprite sprite={r.sprite} size={30} />
              <div className={cx('w-40 truncate text-sm', r.ours ? 'font-semibold' : 'text-mute')}>{r.name}{r.ours ? '' : ' (threat)'}</div>
              <div className="flex-1"><motion.div layout className="h-4 rounded" style={{ width: `${(100 * r.eff) / max}%`, background: r.ours ? '#ef4136' : '#3a414e' }} /></div>
              <div className="w-12 text-right text-sm font-semibold">{r.eff}</div>
            </motion.div>
          ))}
        </div>
      </div>
    </div>
  );
}

export function ThreatTab({ t }: { t: TP }) {
  return (
    <div className="grid lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)] gap-6">
      <div>
        <h2 className="text-xl font-bold mb-3">Watch out for</h2>
        <div className="flex flex-col gap-2">{t.watchOuts.map((w, i) => <Card key={i} className="px-4 py-3 text-[14.5px]"><Markdown text={w} /></Card>)}</div>
      </div>
      <div>
        <h2 className="text-xl font-bold mb-1">Biggest threats in the pool</h2>
        <p className="text-mute text-sm mb-3">Every draftable Pokémon you don't own, damage-calculated against your roster with its usual set.</p>
        <div className="flex flex-col gap-2">
          {t.threats.map(x => (
            <Card key={x.entry.name} className="p-3 flex gap-3 items-start">
              <Sprite sprite={x.entry.sprite} size={60} />
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2"><b>{x.entry.name}</b><span className="text-[12px] text-mute">{x.entry.points} pts · {x.speed} Spe · outspeeds {x.outspeeds}/{t.roster.length}</span></div>
                <div className="flex flex-wrap gap-1.5 mt-1">{x.hits.slice(0, 3).map(h => <span key={h.name} className="text-[12px] rounded-md px-1.5 py-0.5 bg-[#2a1517] text-[#ffb3ad]">{h.name} {pct(Math.min(h.frac, 9.99))} <span className="opacity-70">{h.move}</span></span>)}</div>
                <div className="text-[13px] mt-1.5"><span className="text-mute">Answer: </span><b className="text-good">{x.answer.name}</b> {x.answer.move} ({pct(Math.min(x.answer.frac, 9.99))})</div>
              </div>
            </Card>
          ))}
        </div>
      </div>
    </div>
  );
}

export function DraftTab({ names, core, seat: seat0 }: { names: string[]; core: string[]; seat: number }) {
  const [seat, setSeat] = useStored('draft.seat', seat0);
  const [useState_, setUseState] = useState(false);
  const [data, setData] = useState<DraftPlan | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let alive = true;
    setBusy(true); setErr(null);
    api.post<DraftPlan>('/api/draft-plan', { names, core, seat, sims: 200, useState: useState_ })
      .then(d => { if (alive) { setData(d); setBusy(false); } })
      .catch(e => { if (alive) { setErr(String(e.message)); setBusy(false); } });
    return () => { alive = false; };
  }, [names.join(), seat, useState_]);
  return (
    <div className="flex flex-col gap-4">
      <p className="text-mute text-sm max-w-3xl">200 simulated snake drafts: the other seats are bots that value ladder usage against price. At each of your picks the plan takes the member you would most likely lose by waiting.</p>
      <div className="flex flex-wrap items-center gap-4">
        <div className="flex items-center gap-2"><span className="text-sm text-mute">Your seat</span>
          <div className="flex gap-1">{[1, 2, 3, 4, 5, 6, 7].map(s => <button key={s} onClick={() => setSeat(s)} className={cx('w-10 h-10 rounded-lg font-bold cursor-pointer', s === seat ? 'bg-accent' : 'bg-raise text-mute hover:text-ink')}>{s}</button>)}</div>
        </div>
        <Toggle id="use-state" checked={useState_} onChange={setUseState} label="Use picks already in the draft board" />
        {busy && <Thinking label="simulating drafts" />}
      </div>
      <ErrorBox error={err} />
      {data && (
        <>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 max-w-2xl">
            <Kpi label="Expected members you get" value={`${data.expected.toFixed(1)}/${data.size}`} tone={tone(data.expected / data.size, 0.85, 0.65)} />
            <Kpi label="Chance to get all of them" value={pct(data.all, 1)} />
          </div>
          <div className="flex flex-col gap-2">
            {data.plan.map(p => {
              const col = p.available >= 0.75 ? '#36c47c' : p.available >= 0.4 ? '#f2b33d' : '#ff5d52';
              return (
                <Card key={p.round} className="p-3 flex flex-wrap items-center gap-4">
                  <div className="w-16"><div className="font-extrabold text-lg">R{p.round}</div><div className="text-[11px] text-dim">pick #{p.pick}</div></div>
                  <Sprite sprite={p.entry.sprite} size={52} />
                  <div className="w-40"><b>{p.entry.name}</b><div className="text-[12px] text-mute">{p.entry.points} pts</div></div>
                  <div className="w-44"><Meter value={p.available} color={col} /><div className="text-[12px] mt-1"><b style={{ color: col }}>{pct(p.available)}</b> <span className="text-mute">still available</span></div></div>
                  <div className="text-[12.5px] text-mute w-48">{p.available < 0.35 ? 'Very likely gone: plan on a backup' : p.goneNext > 0.25 ? `${pct(p.goneNext)} gone by your next pick` : 'Safe to wait'}</div>
                  <div className="flex-1 flex items-center gap-2 flex-wrap"><span className="text-[12px] text-dim">If sniped:</span>
                    {p.backups.map(b => <span key={b.name} className="inline-flex items-center gap-1 bg-raise rounded-lg pr-2 text-[12.5px]"><Sprite sprite={b.sprite} size={30} />{b.name} <span className="text-dim">{b.points}</span></span>)}</div>
                </Card>
              );
            })}
          </div>
        </>
      )}
    </div>
  );
}

function EvidenceTab({ t }: { t: TP }) {
  return (
    <div className="grid lg:grid-cols-2 gap-6">
      <div>
        <h2 className="text-xl font-bold mb-3">Round robin vs the other top teams</h2>
        {t.vsNamed.length ? (
          <div className="flex flex-col gap-2">
            {t.vsNamed.map(v => (
              <div key={v.id} className="flex items-center gap-3">
                <Link to={`/team/${v.id}`} className="w-64 truncate text-sm hover:text-accent2">{v.name}</Link>
                <div className="flex-1"><Meter value={v.win} color={v.win >= 0.5 ? '#36c47c' : '#ff5d52'} /></div>
                <div className="w-24 text-right text-sm"><b>{pct(v.win)}</b> <span className="text-dim">Bo5 {pct(v.bo)}</span></div>
              </div>
            ))}
          </div>
        ) : <p className="text-mute">Screened out before the final round robin.</p>}
      </div>
      <div className="flex flex-col gap-3">
        <h2 className="text-xl font-bold">Against rosters drafted around it</h2>
        {t.field_win !== null ? <p className="text-[15px]"><b className={tone(t.field_win, 0.6, 0.5)}>{pct(t.field_win)}</b> game win (95% CI {pct(t.field_ci?.[0])}–{pct(t.field_ci?.[1])}, {t.field_games} games), mean Bo5 <b>{pct(t.field_bo5)}</b>. Opponents come from simulated exclusive drafts in which this roster is already taken.</p> : <p className="text-mute">Not tested (screened only).</p>}
        <p className="text-sm text-mute">Source: {t.source}. How good is the AI that played these games? See <Link to="/audit" className="text-info">AI audit</Link>.</p>
      </div>
    </div>
  );
}

export { STATUS_COLOR };
