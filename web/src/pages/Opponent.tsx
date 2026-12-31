import { useEffect, useMemo, useState } from 'react';
import { cached, type Catalogue, type Entry } from '../lib/api';
import { defaultBring, emptySide, TeamSide, useMyRosterTeam, type SideCfg } from '../components/TeamSide';
import { useJob, useResource, useStored } from '../lib/hooks';
import { Button, Card, Field, inputCls, JobPanel, Kpi, Loading, Markdown, PageHeader, Segmented, Sprite, cx } from '../components/ui';

type Opt = { names: string[]; mix: number; row: number[]; worst: number };
type Summary = {
  k: number; chosen: number; robust: number; games: number; value: number; valueBo: number; bestOf: number;
  mine: Opt[]; theirs: { names: string[]; mix: number }[];
  deep: { vs: string[]; p: number; ci: [number, number]; games: number }[];
  leads: { pair: string[]; games: number; win: number; ci: [number, number] }[];
};
type Result = { markdown: string; file: string; theirs: string[]; summary?: Summary };
type Stage = 'preview' | 'bring';

const pct = (v: number) => `${Math.round(v * 100)}%`;
// P(win a best-of-n series) from a per-game win chance p
const bestOf = (p: number, n: number) => {
  const need = Math.ceil(n / 2); let t = 0;
  const C = (a: number, b: number) => { let r = 1; for (let i = 1; i <= b; i++) r = r * (a - b + i) / i; return r; };
  for (let l = 0; l < need; l++) t += C(need - 1 + l, l) * p ** need * (1 - p) ** l;
  return t;
};
const heat = (v: number) => `hsl(${Math.round(v * 130)} 60% ${22 + v * 10}%)`;

function Mons({ names, by, size = 72 }: { names: string[]; by: Map<string, Entry>; size?: number }) {
  return (
    <div className="flex flex-wrap gap-2">
      {names.map(n => {
        const e = by.get(n);
        return (
          <div key={n} className="flex flex-col items-center w-[92px] text-center">
            {e ? <Sprite sprite={e.sprite} size={size} title={n} /> : <div style={{ width: size, height: size }} />}
            <div className="text-[12.5px] font-semibold leading-tight">{n}</div>
          </div>
        );
      })}
    </div>
  );
}

function Plan({ s, by }: { s: Summary; by: Map<string, Entry> }) {
  const chosen = s.mine[s.chosen];
  const verb = s.k <= 4 ? 'Pick' : 'Bring';
  const mixed = s.mine.map((o, i) => ({ ...o, i })).filter(o => o.mix > 0.05);
  const lead = s.leads[0];
  const deepGames = s.deep.reduce((a, d) => a + d.games, 0);
  const deepP = deepGames ? s.deep.reduce((a, d) => a + d.p * d.games, 0) / deepGames : null;
  const head = deepP ?? s.value;
  return (
    <div className="flex flex-col gap-4">
      <Card className="p-5 border-accent/60">
        <div className="text-[12px] font-bold tracking-widest text-accent">{verb.toUpperCase()} THESE {s.k}</div>
        <div className="mt-3"><Mons names={chosen.names} by={by} size={88} /></div>
        {lead && (
          <div className="mt-3 text-[15px]">
            <span className="text-mute">Usual lead of the pro AI: </span><b>{lead.pair.join(' + ')}</b>
            <span className="text-dim text-[13px]"> · won {pct(lead.win)} of {lead.games} games{s.leads.length > 1 ? ' (other leads below)' : ''}</span>
          </div>
        )}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 mt-4">
          <Kpi label={deepP !== null ? `Win per game (pro AI, ${deepGames} games)` : 'Win per game'} value={pct(head)} hint="The pro AI playing both sides is the most reliable number" />
          <Kpi label={`Win the Bo${s.bestOf}`} value={pct(bestOf(head, s.bestOf))} tone={head >= 0.5 ? 'text-good' : 'text-bad'} />
          <Kpi label="Fast-AI estimate" value={pct(s.value)} hint="Game-theory value from the comparison table (faster, weaker AI): holds even if they guess your pick" />
          <Kpi label="Worst case (fast AI)" value={pct(chosen.worst)} hint="If they pick their best 4 against this one" />
        </div>
        {mixed.length > 1 && (
          <div className="mt-4 text-[14px]">
            <b>Mix it up over the series:</b> {mixed.map(o => `option ${o.i + 1} in ${pct(o.mix)} of games`).join(', ')}.
            <span className="text-dim"> They are close, so switching between them makes you harder to read.</span>
          </div>
        )}
        {s.robust !== s.chosen && <div className="mt-1 text-[14px] text-dim">Safest single choice (best worst case): option {s.robust + 1}.</div>}
      </Card>

      <Card className="p-4 overflow-x-auto">
        <h3 className="font-bold mb-1">All options: your {s.k} vs their likely {s.k}</h3>
        <div className="text-[12.5px] text-dim mb-3">Game win % from {s.games} games per cell with the fast AI (used to compare options; the pro AI number above is more reliable). The % next to their options is how often a smart opponent would pick that 4.</div>
        <table className="text-[13px] border-separate border-spacing-1">
          <thead>
            <tr>
              <th />
              {s.theirs.map((t, j) => (
                <th key={j} className="font-normal text-left align-bottom px-1 min-w-[96px]">
                  <div className="text-mute">Their option {j + 1} <span className="text-dim">({pct(t.mix)})</span></div>
                  <div className="flex flex-wrap gap-0.5 mt-1">{t.names.map(n => by.get(n) && <Sprite key={n} sprite={by.get(n)!.sprite} size={32} title={n} />)}</div>
                </th>
              ))}
              <th className="font-normal text-mute text-left px-1 align-bottom">Worst</th>
            </tr>
          </thead>
          <tbody>
            {s.mine.map((o, i) => (
              <tr key={i} className={cx(i === s.chosen && 'outline outline-2 outline-accent rounded')}>
                <td className="pr-2">
                  <div className="flex items-center gap-1">
                    <span className={cx('w-5 text-right', i === s.chosen ? 'text-accent font-bold' : 'text-mute')}>{i + 1}</span>
                    {o.names.map(n => by.get(n) && <Sprite key={n} sprite={by.get(n)!.sprite} size={36} title={n} />)}
                  </div>
                </td>
                {o.row.map((v, j) => <td key={j} className="text-center font-semibold rounded-md px-2 py-1.5" style={{ background: heat(v) }}>{pct(v)}</td>)}
                <td className="text-center font-bold px-2">{pct(o.worst)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>

      {s.leads.length > 1 && (
        <Card className="p-4">
          <h3 className="font-bold mb-2">Leads the pro AI used with this pick</h3>
          <div className="flex flex-col gap-1 text-[14px]">
            {s.leads.slice(0, 4).map(l => (
              <div key={l.pair.join()} className="flex gap-3"><b className="min-w-[220px]">{l.pair.join(' + ')}</b>
                <span>{pct(l.win)} win</span><span className="text-dim">{l.games} games (95%: {pct(l.ci[0])}–{pct(l.ci[1])})</span></div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}

export default function Opponent() {
  const { data: pool } = useResource<Entry[]>('/api/pool');
  const [cat, setCat] = useState<Catalogue | null>(null);
  const mineTeam = useMyRosterTeam(pool);
  const [stage, setStage] = useStored<Stage>('opp.stage', 'preview');
  const [me, setMe] = useStored<SideCfg>('opp.me', emptySide());
  const [them, setThem] = useStored<SideCfg>('opp.them', emptySide());
  const [name, setName] = useStored('opp.name', '');
  const [games, setGames] = useStored('opp.games2', 20);
  const [showReport, setShowReport] = useState(false);
  const job = useJob<Result>();
  const preview = stage === 'preview';
  const max = preview ? 6 : 12;
  useEffect(() => { cached<Catalogue>('/api/catalogue').then(setCat).catch(() => {}); }, []);
  // first visit: you = saved roster (or the #1 team), them = the #2 team
  useEffect(() => {
    if (!cat?.teams.length || pool === null) return;
    if (me.mode === 'catalogue' && !me.teamId) {
      const t = mineTeam || cat.teams[0];
      setMe({ ...emptySide(t.id), bring: defaultBring(t, max) });
    }
    if (them.mode === 'catalogue' && !them.teamId) {
      const t = cat.teams[1] || cat.teams[0];
      setThem({ ...emptySide(t.id), bring: defaultBring(t, max) });
    }
  }, [cat, mineTeam]);
  const by = useMemo(() => new Map((pool || []).map(e => [e.name, e])), [pool]);
  if (!pool || !cat) return <Loading />;
  const count = (c: SideCfg) => (c.paste.trim() ? c.paste.trim().split(/\n\s*\n/).length : 0);   // sets are separated by blank lines
  const okSide = (c: SideCfg) => { const n = count(c); return n >= 4 && n <= max; };
  const ready = okSide(me) && okSide(them);
  const run = () => job.start('/api/opponent/analyse', {
    stage, name: name || 'opponent', games, deep: games * 2, mine: [], minePaste: me.paste, paste: them.paste,
  });
  return (
    <div>
      <PageHeader title="Opponent" sub={preview
        ? 'Team preview: you both see 6. Which 4 should you pick, and who leads? Every 4-of-6 pairing is simulated and solved as a game, so the advice holds even if they guess yours.'
        : 'Before the match: which 6 of your roster to bring against this opponent\'s roster.'} />
      <Segmented className="mb-4" value={stage} onChange={setStage} options={[
        { value: 'preview', label: 'Team preview: pick 4 of 6' },
        { value: 'bring', label: 'Before the match: bring 6' },
      ]} />
      <div className="grid lg:grid-cols-2 gap-4">
        <TeamSide label={preview ? 'Your 6' : 'Your roster'} cat={cat} cfg={me} onChange={setMe} accent max={max} pool={pool} mine={mineTeam} />
        <TeamSide label={preview ? 'Their 6' : 'Their roster'} cat={cat} cfg={them} onChange={setThem} max={max} pool={pool} mine={mineTeam}
          exclude={me.bring} namesHint="Sets are assumed from ladder usage. If you know their real sets, edit them below or paste their sheet." />
      </div>
      <div className="grid grid-cols-2 gap-3 max-w-md mt-4">
        <Field label="Opponent name"><input value={name} onChange={e => setName(e.target.value)} className={inputCls} placeholder="e.g. Seat 5" /></Field>
        <Field label="Games per pairing" hint={preview ? '20 ≈ 5–10 minutes' : '30 ≈ 5–10 minutes'}>
          <input type="number" min={6} max={200} value={games} onChange={e => setGames(+e.target.value)} className={inputCls} /></Field>
      </div>
      <div className="flex gap-3 items-center mt-4">
        <Button kind="primary" size="lg" disabled={!ready || job.running} onClick={run}>{preview ? 'Find my best 4' : 'Find my best 6'}</Button>
        {!ready && <span className="text-mute text-sm">Needs 4–{max} Pokémon on each side.</span>}
      </div>
      <div className="mt-4 flex flex-col gap-4">
        <JobPanel job={job.job} log={job.log} error={job.error} title="Simulating the match" />
        {job.result?.summary && <Plan s={job.result.summary} by={by} />}
        {job.result && (
          <Card className="p-4">
            <button className="font-semibold text-mute hover:text-ink cursor-pointer" onClick={() => setShowReport(v => !v)}>
              {showReport ? '▾' : '▸'} Full report: threats, speed tiers, sets <span className="text-dim text-[12px]">(saved as reports/{job.result.file})</span>
            </button>
            {showReport && <div className="mt-3"><Markdown text={job.result.markdown} /></div>}
          </Card>
        )}
      </div>
    </div>
  );
}
