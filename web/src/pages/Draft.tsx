import { AnimatePresence, motion } from 'framer-motion';
import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { api, cached, type Catalogue, type Entry, type Meta } from '../lib/api';
import { useJob, useResource, useStored } from '../lib/hooks';
import { pct, tone } from '../lib/poke';
import { Button, Card, cx, ErrorBox, JobPanel, Kpi, Loading, Meter, PageHeader, PokemonPicker, Select, Sprite, Thinking } from '../components/ui';

type State = { mySeat: number; players: string[]; picks: Record<string, string[]> };
type Rec = { entry: Entry; mean: number; sd: number; example: string[] };
type TeamSum = { id: string; name: string; rank: number; finalist: boolean; style: string; elo: number | null; strength: number; value: number;
  expected: number; size: number; coreAll: number; owned: string[]; lost: string[]; feasible: boolean; note: string; core: string[]; members: Entry[] };
type Step = { entry: Entry; pick: number; round: number; available: number; goneNext: number; core: boolean; backups: Entry[] };
type Path = TeamSum & { steps: Step[]; lostDetail: { entry: Entry; by: number; core: boolean; backups: Entry[] }[]; dropped: Entry[]; ownedEntries: Entry[] };
type PathResp = {
  board: { pickNo: number; onClock: number | null; myTurn: boolean; myNext: number[]; spent: number; budget: number; mine: number; rosterMax: number; players: number; sims: number };
  path: Path | null; teams: TeamSum[]; switch: TeamSum[]; penalties: { core: number; bench: number; margin: number }; scale: string;
};
type COpt = { id: string; name: string; roster: Entry[]; kept: string[]; win: number; ci: [number, number]; games: number; bo: number };
type Contingency = { missing?: boolean; seat: number; games: number; updated?: string; finished?: string;
  predraft: { options: COpt[]; field: string[] } | null;
  teams: Record<string, { name: string; scenarios: { lost: string[]; prob: number; decisionPick: number; options: COpt[]; field: string[]; advice: string; switch: boolean }[] }> };
type Verify = { options: { id: string; name: string; roster: Entry[]; kept: string[]; win: number; ci: [number, number]; games: number; bo: number }[]; field: string[] };

export default function Draft() {
  const { data: pool } = useResource<Entry[]>('/api/pool');
  const { data: meta } = useResource<Meta>('/api/meta');
  const [cat, setCat] = useState<Catalogue | null>(null);
  const [st, setSt] = useState<State | null>(null);
  const [teamId, setTeamId] = useStored<string>('draft.team', '');
  const [dirty, setDirty] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [path, setPath] = useState<PathResp | null>(null);
  const [busy, setBusy] = useState(false);
  const rec = useJob<{ recs: Rec[] }>();
  const [cont, setCont] = useState<Contingency | null>(null);
  const verify = useJob<Verify>();

  useEffect(() => { api.get<State>('/api/draft/state').then(setSt).catch(e => setErr(e.message)); cached<Catalogue>('/api/catalogue').then(setCat).catch(() => {}); }, []);
  useEffect(() => { if (cat?.teams.length && !cat.teams.some(t => t.id === teamId)) setTeamId(cat.teams[0].id); }, [cat]);
  const boardKey = st ? JSON.stringify([st.mySeat, st.picks]) : '';
  useEffect(() => {
    if (!st || !teamId) return;
    let alive = true;
    setBusy(true);
    const h = setTimeout(() => api.post<PathResp>('/api/draft/path', { mySeat: st.mySeat, picks: st.picks, teamId })
      .then(r => { if (alive) { setPath(r); setBusy(false); setErr(null); } })
      .catch(e => { if (alive) { setErr(e.message); setBusy(false); } }), 300);
    return () => { alive = false; clearTimeout(h); };
  }, [boardKey, teamId]);
  useEffect(() => { verify.reset(); }, [boardKey, teamId]);
  useEffect(() => { if (st) api.get<Contingency>(`/api/draft/contingency?seat=${st.mySeat}`).then(setCont).catch(() => setCont(null)); }, [st?.mySeat]);

  const by = useMemo(() => new Map((pool || []).map(e => [e.name, e])), [pool]);
  if (!pool || !meta || !st || !cat) return <Loading />;

  const n = meta.players;
  const taken = new Set(Object.values(st.picks).flat());
  const update = (s: State) => { setSt(s); setDirty(true); };
  const save = async () => { await api.put('/api/draft/state', st); setDirty(false); };
  const mine = st.picks[st.mySeat] || [];
  const draftIt = (name: string) => update({ ...st, picks: { ...st.picks, [st.mySeat]: [...mine, name] } });
  const b = path?.board;
  const p = path?.path;

  return (
    <div>
      <PageHeader title="Draft assistant"
        sub="Choose the team you are going for. After every pick on the board the plan updates: what to take next, what is gone and what replaces it, and whether another team has become the better path."
        right={<div className="flex gap-2 items-center">{dirty && <span className="text-warn text-sm">unsaved</span>}<Button kind="primary" disabled={!dirty} onClick={save}>Save draft board</Button></div>} />
      <ErrorBox error={err} />

      {/* target team */}
      <Card className="p-4 mb-5 flex flex-wrap items-center gap-4">
        <div className="text-sm text-mute font-semibold">Going for</div>
        <Select id="target" value={teamId} onChange={setTeamId} className="min-w-[320px] flex-1 max-w-[520px]"
          options={cat.teams.map(t => ({ value: t.id, label: `#${t.rank} ${t.name}${t.finalist ? '' : ' (screened)'}` }))} />
        {p && <div className="flex items-end">{p.members.filter(m => p.core.includes(m.name)).map(m => <Sprite key={m.name} sprite={m.sprite} size={48} title={m.name} />)}</div>}
        <Link to={`/team/${teamId}`} className="text-info text-sm">Team plan</Link>
        <div className="flex-1" />
        {busy && <Thinking label="simulating the rest of the draft" />}
      </Card>

      <div className="grid xl:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)] gap-6">
        {/* board */}
        <div className="flex flex-col gap-2 order-2 xl:order-1">
          <div className="flex items-center gap-3 mb-1 flex-wrap">
            <h2 className="text-xl font-bold">Draft board</h2>
            {b && <span className="text-sm text-mute">pick #{b.pickNo}{b.onClock ? ` · seat ${b.onClock} on the clock` : ' · draft complete'}</span>}
            <div className="flex-1" />
            {taken.size > 0 && <Button size="sm" kind="danger" onClick={() => { if (confirm('Clear every pick on the board?')) update({ ...st, picks: Object.fromEntries(Object.keys(st.picks).map(k => [k, []])) }); }}>Clear board</Button>}
          </div>
          {Array.from({ length: n }, (_, i) => i + 1).map(seat => {
            const picks = st.picks[seat] || [];
            const me = seat === st.mySeat;
            return (
              <Card key={seat} className={cx('p-3', me && 'border-accent/60', b?.onClock === seat && 'ring-1 ring-warn/60')}>
                <div className="flex items-center gap-2 mb-2">
                  <span className={cx('w-9 h-9 rounded-lg grid place-items-center font-extrabold', me ? 'bg-accent' : 'bg-raise')}>{seat}</span>
                  <input aria-label={`seat ${seat} name`} value={st.players[seat - 1] || ''} placeholder={me ? 'You' : `Player ${seat}`}
                    onChange={e => { const pl = [...st.players]; while (pl.length < n) pl.push(''); pl[seat - 1] = e.target.value; update({ ...st, players: pl }); }}
                    className="bg-transparent font-semibold outline-none flex-1 h-9 text-[16px]" />
                  {!me && <button className="text-[12px] text-info cursor-pointer min-h-9" onClick={() => update({ ...st, mySeat: seat })}>This is me</button>}
                  {me && <span className="text-[12px] text-accent2 font-bold">YOU · {b?.spent ?? 0}/{meta.budget} pts</span>}
                  {b?.onClock === seat && <span className="text-[12px] text-warn font-bold">ON THE CLOCK</span>}
                </div>
                <PokemonPicker id={`seat-${seat}`} pool={pool.filter(e => !taken.has(e.name) || picks.includes(e.name))} value={picks}
                  onChange={v => update({ ...st, picks: { ...st.picks, [seat]: v } })} placeholder="Type a pick…" />
              </Card>
            );
          })}
          <Card className="p-4 mt-3">
            <h3 className="font-bold">Second opinion: best pick for any roster</h3>
            <p className="text-mute text-sm mt-1">Ignores your target team. Plays out the rest of the draft for the 12 strongest candidates (about a minute).</p>
            <Button size="sm" className="mt-3" disabled={rec.running} onClick={() => rec.start('/api/draft/recommend', { mySeat: st.mySeat, picks: st.picks, candidates: 12, rollouts: 6 })}>Recommend</Button>
            <div className="mt-3 flex flex-col gap-2">
              <JobPanel job={rec.job} log={rec.log} error={rec.error} title="Simulating drafts" />
              {rec.result?.recs.slice(0, 6).map((r, i) => (
                <div key={r.entry.name} className="flex items-center gap-2">
                  <span className="w-5 text-dim font-bold">{i + 1}</span><Sprite sprite={r.entry.sprite} size={36} />
                  <span className="flex-1">{r.entry.name} <span className="text-dim text-sm">{r.entry.points} pts</span></span>
                  <span className="text-sm text-mute">{r.mean.toFixed(3)}</span>
                  {!taken.has(r.entry.name) && <Button size="sm" kind="quiet" onClick={() => draftIt(r.entry.name)}>Draft</Button>}
                </div>
              ))}
            </div>
          </Card>
        </div>

        {/* path */}
        <div className={cx('flex flex-col gap-4 order-1 xl:order-2 transition-opacity', busy && p && 'opacity-50 pointer-events-none')}>
          {!p ? <Loading what="planning" /> : (
            <>
              <NextPick p={p} b={b!} onDraft={draftIt} />
              <Prepared cont={cont} p={p} b={b!} onSwitch={setTeamId} />
              <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
                <Kpi label="Members you will likely get" value={`${p.expected.toFixed(1)}/${p.size}`} tone={tone(p.expected / p.size, 0.85, 0.65)} />
                {p.lostDetail.some(l => l.core)
                  ? <Kpi label="Core members already taken" value={`${p.lostDetail.filter(l => l.core).length} of ${p.core.length}`} tone="text-bad" hint="see the replacements below" />
                  : <Kpi label="Chance to get the whole core" value={pct(p.coreAll)} tone={tone(p.coreAll, 0.5, 0.2)} hint="the 4 Pokémon this team plays most" />}
                <Kpi label="Points left" value={`${b!.budget - b!.spent}`} />
                <Kpi label="Slots left" value={`${b!.rosterMax - b!.mine}`} />
              </div>
              <TeamStatus p={p} />
              {path!.switch.length > 0 && <SwitchPanel cur={p} opts={path!.switch} scale={path!.scale} onSwitch={setTeamId} verify={verify}
                onVerify={() => verify.start('/api/draft/verify', { mySeat: st.mySeat, picks: st.picks, teamIds: [p.id, ...path!.switch.map(x => x.id)], games: 12 })} />}
              <Steps p={p} canDraft={!!b?.myTurn} onDraft={draftIt} />
              {p.lostDetail.length > 0 && <Lost p={p} canDraft={!!b?.myTurn} onDraft={draftIt} />}
              {p.dropped.length > 0 && (
                <Card className="p-4 text-sm"><b className="text-warn">No room left for:</b> {p.dropped.map(e => e.name).join(', ')}. Your picks so far use too many points or slots for the whole team.</Card>
              )}
              <AllTeams teams={path!.teams} cur={p.id} scale={path!.scale} onPick={setTeamId} pen={path!.penalties} />
              {path!.switch.length === 0 && (
                <Card className={cx('p-4 flex flex-wrap items-center gap-3', p.lostDetail.filter(l => l.core).length >= 2 && 'border-warn/60')}>
                  <span className="text-sm text-mute flex-1">{p.lostDetail.filter(l => l.core).length >= 2 ? <><b className="text-warn">Your core is broken</b> ({p.lostDetail.filter(l => l.core).length} of {p.core.length} taken). </> : null}No team is clearly better from this board by the estimate. To check with real games anyway, simulate your likely roster against the two closest options.</span>
                  <Button size="sm" disabled={verify.running} onClick={() => verify.start('/api/draft/verify', { mySeat: st.mySeat, picks: st.picks, teamIds: [p.id, ...path!.teams.filter(x => x.id !== p.id).slice(0, 2).map(x => x.id)], games: 12 })}>Verify by simulation</Button>
                </Card>
              )}
              {path!.switch.length === 0 && <VerifyResult verify={verify} cur={p.id} onSwitch={setTeamId} />}
            </>
          )}
          <div className="text-[12px] text-dim">{b ? `Based on ${b.sims} simulated drafts: the other seats are bots that value meta usage against price.` : ''}</div>
        </div>
      </div>
    </div>
  );
}

function NextPick({ p, b, onDraft }: { p: Path; b: PathResp['board']; onDraft: (n: string) => void }) {
  const next = p.steps[0];
  if (!b.onClock) return <Card className="p-5"><b className="text-xl">The draft is complete.</b></Card>;
  if (!next) return <Card className="p-5"><b>Every member of this team is drafted, taken or out of budget.</b> <span className="text-mute">See the replacements below.</span></Card>;
  return (
    <motion.div layout className={cx('rounded-2xl border p-5', b.myTurn ? 'bg-[radial-gradient(120%_140%_at_90%_0%,#3a1715_0%,#161a21_60%)] border-accent/60' : 'bg-panel border-line')}>
      <div className={cx('text-sm font-bold', b.myTurn ? 'text-accent2' : 'text-mute')}>{b.myTurn ? `YOUR PICK (#${b.pickNo})` : `Your next pick: #${b.myNext[0]} (${b.myNext[0] - b.pickNo} picks away)`}</div>
      <div className="flex items-center gap-4 mt-2 flex-wrap">
        <Sprite sprite={next.entry.sprite} size={96} />
        <div className="flex-1 min-w-[200px]">
          <div className="text-[30px] font-extrabold leading-tight">{b.myTurn ? 'Take ' : 'Plan: '}{next.entry.name}</div>
          <div className="text-mute">{next.entry.points} pts{next.core ? ' · core member' : ''} · {b.myTurn ? `${pct(next.goneNext)} chance it is gone by your next pick` : `${pct(next.available)} chance it is still there`}</div>
        </div>
        {b.myTurn && <Button kind="primary" size="lg" onClick={() => onDraft(next.entry.name)}>Draft {next.entry.name}</Button>}
      </div>
    </motion.div>
  );
}

function TeamStatus({ p }: { p: Path }) {
  const lostBy = new Map(p.lostDetail.map(l => [l.entry.name, l.by]));
  const dropped = new Set(p.dropped.map(e => e.name));
  return (
    <Card className="p-4">
      <div className="flex flex-wrap gap-1.5">
        {p.members.map(m => {
          const owned = p.owned.includes(m.name), lost = lostBy.has(m.name), drop = dropped.has(m.name);
          const core = p.core.includes(m.name);
          return (
            <div key={m.name} title={owned ? 'drafted' : lost ? (lostBy.get(m.name)! > 0 ? `taken by seat ${lostBy.get(m.name)}` : 'clashes with your picks (same line)') : drop ? 'no room left' : 'still open'}
              className={cx('flex flex-col items-center w-[76px] rounded-xl py-1 border', owned ? 'bg-[#16301f] border-good/50' : lost ? 'bg-[#2a1517] border-bad/40' : drop ? 'border-warn/40' : 'border-line')}>
              <Sprite sprite={m.sprite} size={44} dim={lost} />
              <span className={cx('text-[11px] truncate w-full text-center', lost && 'line-through text-dim')}>{m.name}</span>
              <span className={cx('text-[10px] font-bold', owned ? 'text-good' : lost ? 'text-bad' : core ? 'text-accent2' : 'text-dim')}>
                {owned ? 'DRAFTED' : lost ? (lostBy.get(m.name)! > 0 ? `SEAT ${lostBy.get(m.name)}` : 'CLASH') : drop ? 'NO ROOM' : core ? 'CORE' : 'open'}
              </span>
            </div>
          );
        })}
      </div>
    </Card>
  );
}

function Steps({ p, canDraft, onDraft }: { p: Path; canDraft: boolean; onDraft: (n: string) => void }) {
  return (
    <div>
      <h2 className="text-xl font-bold mb-2">Your path</h2>
      <div className="flex flex-col gap-2">
        <AnimatePresence initial={false}>
          {p.steps.map((s, i) => {
            const col = s.available >= 0.75 ? '#36c47c' : s.available >= 0.4 ? '#f2b33d' : '#ff5d52';
            return (
              <motion.div key={s.entry.name} layout initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, height: 0 }}>
                <Card className={cx('p-3 flex flex-wrap items-center gap-3', i === 0 && 'border-accent/40')}>
                  <div className="w-14"><div className="font-extrabold">#{s.pick}</div><div className="text-[11px] text-dim">round {s.round}</div></div>
                  <Sprite sprite={s.entry.sprite} size={48} />
                  <div className="w-36"><b>{s.entry.name}</b><div className="text-[12px] text-mute">{s.entry.points} pts{s.core ? <span className="text-accent2 font-bold"> · CORE</span> : ''}</div></div>
                  <div className="w-36"><Meter value={s.available} color={col} /><div className="text-[12px] mt-1"><b style={{ color: col }}>{pct(s.available)}</b> <span className="text-mute">still there</span></div></div>
                  <div className="flex-1 flex items-center gap-1.5 flex-wrap min-w-[180px]">
                    <span className="text-[11px] text-dim">if gone:</span>
                    {s.backups.map(x => <span key={x.name} className="inline-flex items-center gap-0.5 bg-raise rounded-lg pr-2 text-[12px]"><Sprite sprite={x.sprite} size={28} />{x.name}</span>)}
                  </div>
                  {i === 0 && canDraft && <Button size="sm" kind="primary" onClick={() => onDraft(s.entry.name)}>Draft</Button>}
                </Card>
              </motion.div>
            );
          })}
        </AnimatePresence>
      </div>
    </div>
  );
}

function Lost({ p, canDraft, onDraft }: { p: Path; canDraft: boolean; onDraft: (n: string) => void }) {
  return (
    <div>
      <h2 className="text-xl font-bold mb-2">Taken: replace with</h2>
      <div className="flex flex-col gap-2">
        {p.lostDetail.map(l => (
          <Card key={l.entry.name} className="p-3 flex flex-wrap items-center gap-3">
            <Sprite sprite={l.entry.sprite} size={44} dim />
            <div className="w-40"><b className="line-through text-mute">{l.entry.name}</b><div className="text-[12px] text-bad">{l.by > 0 ? `taken by seat ${l.by}` : 'same line as one of your picks'}{l.core ? ' · core' : ''}</div></div>
            <div className="flex-1 flex flex-wrap gap-1.5">
              {l.backups.map(x => (
                <button key={x.name} disabled={!canDraft} onClick={() => onDraft(x.name)} title={canDraft ? `Draft ${x.name}` : 'draft it when it is your pick'}
                  className={cx('inline-flex items-center gap-1 bg-raise rounded-lg pr-2.5 h-10 text-[13px] font-semibold', canDraft ? 'cursor-pointer hover:bg-[#303744]' : 'cursor-default')}>
                  <Sprite sprite={x.sprite} size={34} />{x.name} <span className="text-dim font-normal">{x.points}</span>
                </button>
              ))}
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}

function SwitchPanel({ cur, opts, scale, onSwitch, verify, onVerify }: { cur: Path; opts: TeamSum[]; scale: string; onSwitch: (id: string) => void;
  verify: ReturnType<typeof useJob<Verify>>; onVerify: () => void }) {
  return (
    <Card className="p-4 border-warn/50">
      <div className="flex flex-wrap items-center gap-2">
        <h2 className="text-xl font-bold flex-1">A better path may exist</h2>
        <Button size="sm" disabled={verify.running} onClick={onVerify}>Verify by simulation</Button>
      </div>
      <p className="text-sm text-mute mt-1">From this board these teams look stronger than finishing {cur.name} (estimate on {scale}, minus expected missing members). Verify plays the rosters you would really end up with against the same opponents.</p>
      <div className="flex flex-col gap-2 mt-3">
        {opts.map(o => (
          <div key={o.id} className="flex flex-wrap items-center gap-3 bg-panel2 rounded-xl p-2.5">
            <div className="flex items-end">{o.members.filter(m => o.core.includes(m.name)).map(m => <Sprite key={m.name} sprite={m.sprite} size={40} title={m.name} />)}</div>
            <div className="flex-1 min-w-[180px]"><b>{o.name}</b>
              <div className="text-[12px] text-mute">core complete {pct(o.coreAll)} · likely {o.expected.toFixed(1)}/{o.size}{o.owned.length ? ` · keeps ${o.owned.join(', ')}` : ''}</div></div>
            <div className="text-right"><div className="font-bold text-good">+{(o.value - cur.value).toFixed(0)}</div><div className="text-[11px] text-dim">est. Elo</div></div>
            <Button size="sm" onClick={() => onSwitch(o.id)}>Switch to this team</Button>
          </div>
        ))}
      </div>
      <div className="mt-3"><VerifyResult verify={verify} cur={cur.id} onSwitch={onSwitch} /></div>
    </Card>
  );
}

function VerifyResult({ verify, cur, onSwitch }: { verify: ReturnType<typeof useJob<Verify>>; cur: string; onSwitch: (id: string) => void }) {
  const r = verify.result;
  return (
    <div className="flex flex-col gap-2">
      <JobPanel job={verify.job} log={verify.log} error={verify.error} title="Simulating likely rosters" />
      {r && (
        <Card className="p-4">
          <div className="text-sm text-mute mb-2">Same opponents for every option: {r.field.join(', ')}. Light AI, {r.options[0]?.games} games each.</div>
          {r.options.map((o, i) => (
            <div key={o.id} className={cx('flex flex-wrap items-center gap-3 py-2', i > 0 && 'border-t border-line/60')}>
              <span className={cx('text-xl font-extrabold w-7', i === 0 ? 'text-good' : 'text-dim')}>{i + 1}</span>
              <div className="flex-1 min-w-[200px]">
                <b>{o.name}</b>{o.id === cur && <span className="text-[11px] text-accent2 font-bold ml-2">CURRENT</span>}
                <div className="flex flex-wrap items-end mt-1">{o.roster.map(e => <Sprite key={e.name} sprite={e.sprite} size={30} title={e.name} className={o.kept.includes(e.name) ? '' : 'opacity-60'} />)}</div>
              </div>
              <div className="text-right w-32"><div className={cx('text-lg font-extrabold', tone(o.win, 0.55, 0.45))}>{pct(o.win)}</div><div className="text-[11px] text-dim">{pct(o.ci[0])}–{pct(o.ci[1])} · Bo5 {pct(o.bo)}</div></div>
              {o.id !== cur && <Button size="sm" kind={i === 0 ? 'primary' : 'ghost'} onClick={() => onSwitch(o.id)}>Switch</Button>}
            </div>
          ))}
          <div className="text-[12px] text-dim mt-2">Faded sprites are backups, not members of the original team. When the intervals overlap, the difference is not proven.</div>
        </Card>
      )}
    </div>
  );
}

function AllTeams({ teams, cur, scale, onPick, pen }: { teams: TeamSum[]; cur: string; scale: string; onPick: (id: string) => void; pen: PathResp['penalties'] }) {
  return (
    <details className="group">
      <summary className="cursor-pointer text-mute min-h-11 flex items-center">All teams from this board</summary>
      <Card className="p-4 mt-1 overflow-x-auto">
        <table className="w-full text-[13px]">
          <thead><tr className="text-mute text-left"><th className="font-medium py-1">Team</th><th className="font-medium text-right">Elo</th><th className="font-medium text-right">Core complete</th><th className="font-medium text-right">Likely members</th><th className="font-medium text-right">Estimate</th><th /></tr></thead>
          <tbody>{teams.map(t => (
            <tr key={t.id} className={cx('border-t border-line/60', t.id === cur && 'bg-raise/50')}>
              <td className="py-1.5">{t.name}</td><td className="text-right">{t.strength.toFixed(0)}</td><td className="text-right">{pct(t.coreAll)}</td>
              <td className="text-right">{t.expected.toFixed(1)}/{t.size}</td><td className="text-right font-bold">{t.value.toFixed(0)}</td>
              <td className="text-right">{t.id !== cur && <button className="text-info cursor-pointer min-h-8 px-2" onClick={() => onPick(t.id)}>Go for it</button>}</td>
            </tr>))}</tbody>
        </table>
        <div className="text-[12px] text-dim mt-2">Estimate = {scale} − {pen.core} × (share of the core you will miss)^1.5 − {pen.bench} per missing bench member: about −30 for one missing core member, −250 when the whole core is gone (calibrated on two simulation runs). Treat it as a ranking hint; Verify gives the evidence.</div>
      </Card>
    </details>
  );
}

function Prepared({ cont, p, b, onSwitch }: { cont: Contingency | null; p: Path; b: PathResp['board']; onSwitch: (id: string) => void }) {
  if (!cont || cont.missing) return null;
  const before = b.mine === 0 && b.pickNo <= (b.myNext[0] ?? 0);
  const lost = p.lostDetail.filter(l => l.core).map(l => l.entry.name).sort();
  const scen = cont.teams[p.id]?.scenarios || [];
  const key = (x: string[]) => [...x].sort().join('|');
  const exact = scen.find(s => key(s.lost) === key(lost));
  const diff = (s: { lost: string[] }) => s.lost.filter(x => !lost.includes(x)).length + lost.filter(x => !s.lost.includes(x)).length;
  const close = exact ? null : [...scen].sort((a, c) => diff(a) - diff(c)).find(s => diff(s) <= 1);
  const sc = exact || close;
  const note = cont.finished ? '' : ' (overnight run still in progress)';
  return (
    <Card className="p-4 border-info/40">
      <div className="text-sm font-bold text-info">PREPARED PLAN · pro AI, {cont.games} games per opponent{note}</div>
      {before && cont.predraft && (
        <div className="mt-2">
          <b>Before the draft: which team to go for from seat {cont.seat}</b>
          <div className="flex flex-col gap-1 mt-2">
            {cont.predraft.options.map((o, i) => (
              <div key={o.id} className={cx('flex flex-wrap items-center gap-3 rounded-lg px-2 py-1', o.id === p.id && 'bg-raise')}>
                <span className={cx('w-6 font-extrabold', i === 0 ? 'text-good' : 'text-dim')}>{i + 1}</span>
                <span className="flex-1 min-w-[180px]">{o.name}{o.id === p.id && <span className="text-[11px] text-accent2 font-bold ml-2">CURRENT</span>}</span>
                <span className={cx('font-bold w-12 text-right', tone(o.win, 0.55, 0.45))}>{pct(o.win)}</span>
                <span className="text-[12px] text-dim w-24">{pct(o.ci[0])}–{pct(o.ci[1])}</span>
                {o.id !== p.id && <button className="text-info text-sm cursor-pointer min-h-8" onClick={() => onSwitch(o.id)}>Go for it</button>}
              </div>
            ))}
          </div>
        </div>
      )}
      {!before && sc && (
        <div className="mt-2">
          <div className="text-sm text-mute">{exact ? 'This situation was prepared' : 'Closest prepared situation'}: {sc.lost.length ? `lost ${sc.lost.join(', ')}` : 'no core member lost'} ({pct(sc.prob)} of simulated drafts)</div>
          <div className="text-[22px] font-extrabold mt-1">{sc.switch ? <>Switch to <span className="text-good">{sc.options.find(o => o.id === sc.advice)?.name}</span></> : <>Stay with {p.name}</>}</div>
          <div className="flex flex-col gap-1 mt-2">
            {sc.options.map(o => (
              <div key={o.id} className="flex flex-wrap items-center gap-3 text-sm">
                <span className="flex-1 min-w-[180px]">{o.name}{o.id === p.id && <span className="text-[11px] text-accent2 font-bold ml-2">STAY</span>}</span>
                <span className={cx('font-bold w-12 text-right', tone(o.win, 0.55, 0.45))}>{pct(o.win)}</span>
                <span className="text-[12px] text-dim w-24">{pct(o.ci[0])}–{pct(o.ci[1])}</span>
                {o.id !== p.id && <button className="text-info cursor-pointer min-h-8" onClick={() => onSwitch(o.id)}>Switch</button>}
              </div>
            ))}
          </div>
          <div className="text-[12px] text-dim mt-2">A switch is only advised when its 95% interval is completely above staying.</div>
        </div>
      )}
      {!before && !sc && <div className="text-sm text-mute mt-1">No prepared plan for this board{scen.length ? '' : ' or team'}. Use the live estimate and Verify.</div>}
    </Card>
  );
}
