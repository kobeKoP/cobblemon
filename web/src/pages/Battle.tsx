import { AnimatePresence, motion } from 'framer-motion';
import { useCallback, useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { api, cached, type Catalogue, type Entry } from '../lib/api';
import { useResource, useStored } from '../lib/hooks';
import { defaultBring, emptySide, MY_ROSTER, TeamSide, useMyRosterTeam, type SideCfg } from '../components/TeamSide';
import { DUR, fromView, parse, type BMon, type BRequest, type BView, type Disp, type Ev, type LogRow, type MoveOpt, type Opt, type SwitchOpt } from '../lib/battle';
import { effectiveness, spriteIdFromName, STATUS_COLOR, TYPE_COLORS, typeText } from '../lib/poke';
import { Button, Card, cx, ErrorBox, inputCls, Loading, Segmented, Select, Sprite, Thinking, TypeBadge } from '../components/ui';
import { IconBack, IconBulb, IconClose, IconLog, IconRefresh } from '../components/icons';

/* ===================================================================== setup */
type Setup = { me: SideCfg; ai: SideCfg; level: string };
const LEVELS = [
  { value: 'pro', label: 'Pro: strongest (search + rollouts)' },
  { value: 'search', label: 'Strong: equilibrium search' },
  { value: 'lite', label: 'Medium: light search' },
  { value: 'greedy', label: 'Easy: best damage now' },
  { value: 'random', label: 'Random' },
];

export default function Battle() {
  const [params] = useSearchParams();
  const [setup, setSetup] = useStored<Setup>('battle.setup', { me: emptySide(), ai: emptySide(), level: 'pro' });
  const [view, setView] = useState<BView | null>(null);
  const [starting, setStarting] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [cat, setCat] = useState<Catalogue | null>(null);
  const { data: pool } = useResource<Entry[]>('/api/pool');
  const mine = useMyRosterTeam(pool);

  useEffect(() => { cached<Catalogue>('/api/catalogue').then(setCat).catch(e => setErr(String(e.message))); }, []);
  // first visit / ?me=<id>: pick sensible teams
  useEffect(() => {
    if (!cat?.teams.length) return;
    const me = params.get('me');
    setSetup(s => {
      const byId = (id: string) => id === MY_ROSTER ? ({} as never) : cat.teams.find(t => t.id === id);
      let next = { ...s };
      if (me && byId(me) && (s.me.mode !== 'catalogue' || s.me.teamId !== me || s.me.edited)) next.me = { ...emptySide(me), bring: defaultBring(byId(me)!) };
      if (!byId(next.me.teamId) && next.me.mode === 'catalogue') next.me = { ...emptySide(cat.teams[0].id), bring: defaultBring(cat.teams[0]) };
      if (!byId(next.ai.teamId) && next.ai.mode === 'catalogue') { const t = cat.teams[1] || cat.teams[0]; next.ai = { ...emptySide(t.id), bring: defaultBring(t) }; }
      return next;
    });
  }, [cat]);

  const start = async (s: Setup) => {
    setStarting(true); setErr(null);
    try {
      const v = await api.post<BView>('/api/battle/start', { teamMe: s.me.paste, teamAi: s.ai.paste, level: s.level });
      if (!v.ok) throw new Error(v.error || 'could not start');
      setView(v);
    } catch (e: any) { setErr(String(e.message || e)); }
    setStarting(false);
  };

  if (view) {
    return <Arena key={view.sid} first={view} level={setup.level}
      onExit={() => { api.del(`/api/battle/${view.sid}`).catch(() => {}); setView(null); }}
      onRematch={() => { api.del(`/api/battle/${view.sid}`).catch(() => {}); setView(null); start(setup); }} />;
  }
  return (
    <div className="px-4 sm:px-8 py-6 sm:py-8 max-w-[1320px] mx-auto">
      <div className="flex flex-wrap items-end justify-between gap-4 mb-6">
        <div>
          <h1 className="text-[34px] sm:text-[40px] font-extrabold leading-[1.05] tracking-tight">Battle the AI</h1>
          <p className="text-mute mt-2 max-w-2xl">Real Showdown engine, league format: doubles, level 50, bring 6, pick 4. The AI commits its move before
            seeing yours, but it does know your full sets (moves, items, spreads) and which 4 you brought.</p>
        </div>
      </div>
      {!cat ? <Loading /> : (
        <>
          <div className="grid lg:grid-cols-2 gap-4">
            <TeamSide label="Your team" cat={cat} cfg={setup.me} onChange={me => setSetup(s => ({ ...s, me }))} accent pool={pool ?? undefined} mine={mine} />
            <TeamSide label="AI team" cat={cat} cfg={setup.ai} onChange={ai => setSetup(s => ({ ...s, ai }))} pool={pool ?? undefined} mine={mine} />
          </div>
          <div className="flex flex-wrap items-end gap-4 mt-6">
            <label className="flex flex-col gap-1.5 text-sm"><span className="text-mute font-medium">AI strength</span>
              <Select id="ai-level" value={setup.level} onChange={level => setSetup(s => ({ ...s, level }))} options={LEVELS} className="min-w-[300px]" />
            </label>
            <div className="flex-1" />
            <Button kind="primary" size="lg" disabled={starting || !setup.me.paste.trim() || !setup.ai.paste.trim()} onClick={() => start(setup)}>
              {starting ? <Thinking label="Starting" /> : 'Start battle'}
            </Button>
          </div>
          <div className="mt-4"><ErrorBox error={err} /></div>
        </>
      )}
    </div>
  );
}

/* ===================================================================== arena */
type Pos = [Disp, Disp];
type Reveal = Record<string, { item?: string; ability?: string; moves: string[] }>;
const SPEEDS = [{ value: '1.5', label: 'Slow' }, { value: '1', label: 'Normal' }, { value: '0.5', label: 'Fast' }, { value: '0', label: 'Instant' }];
const sleep = (ms: number) => new Promise(r => setTimeout(r, ms));
const prefersReduced = typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

function Arena({ first, level, onExit, onRematch }: { first: BView; level: string; onExit: () => void; onRematch: () => void }) {
  const [view, setView] = useState<BView>(first);
  const [disp, setDisp] = useState<[Pos, Pos]>([fromView(first.me), fromView(first.foe)]);
  const [msg, setMsg] = useState<{ text: string; tone?: string } | null>({ text: 'Choose 4 Pokémon to bring. The first two you pick lead.' });
  const [playing, setPlaying] = useState(false);
  const [waiting, setWaiting] = useState(false);
  const [rows, setRows] = useState<LogRow[]>([]);
  const [hits, setHits] = useState<Record<string, number>>({});
  const [acting, setActing] = useState<string | null>(null);
  const [turnBanner, setTurnBanner] = useState<number | null>(null);
  const [reveal, setReveal] = useState<Reveal>({});
  const [seen, setSeen] = useState<string[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const [hint, setHint] = useState<{ text: string; values: string[] } | null>(null);
  const [hinting, setHinting] = useState(false);
  const [showLog, setShowLog] = useStored('battle.log', true);
  const [speed, setSpeed] = useStored('battle.speed', prefersReduced ? '0.5' : '1');
  const [inspect, setInspect] = useState<string | null>(null);
  const [nonce, setNonce] = useState(0);
  const skip = useRef(false);
  const foePreview = useRef<BMon[]>(first.foe.team);

  useEffect(() => { setRows(parse(first.log).rows); }, []);

  const play = useCallback(async (evs: Ev[], final: BView) => {
    setPlaying(true); skip.current = false;
    const f = parseFloat(speed);
    for (const ev of evs) {
      const fast = skip.current || f === 0;
      apply(ev, fast);
      const d = DUR[ev.k] * f;
      if (!fast && d > 0) await sleep(d);
    }
    setActing(null); setTurnBanner(null);
    setDisp([fromView(final.me), fromView(final.foe)]);
    setPlaying(false);
    setMsg(final.ended ? null : final.request?.kind === 'switch' ? { text: 'Choose a replacement.' } : final.request ? { text: `What will you do?` } : null);
  }, [speed]);

  function apply(ev: Ev, fast: boolean) {
    const upd = (side: 0 | 1, pos: number, fn: (d: Disp) => Disp) => setDisp(D => {
      if (pos < 0 || pos > 1) return D;
      const n: [Pos, Pos] = [[...D[0]] as Pos, [...D[1]] as Pos];
      n[side][pos] = fn(n[side][pos]); return n;
    });
    const key = (s: number, p: number) => `${s}${p}`;
    switch (ev.k) {
      case 'msg': if (!fast) setMsg({ text: ev.text, tone: ev.tone }); break;
      case 'turn': if (!fast) { setTurnBanner(ev.n); setMsg(null); } break;
      case 'move': if (!fast) { setMsg({ text: ev.text }); setActing(key(ev.side, ev.pos)); setTurnBanner(null); } break;
      case 'hp':
        upd(ev.side, ev.pos, d => d && { ...d, hp: ev.hp, status: ev.status ?? d.status });
        if (!fast) { if (ev.dmg) setHits(h => ({ ...h, [key(ev.side, ev.pos)]: (h[key(ev.side, ev.pos)] || 0) + 1 })); if (ev.text) setMsg({ text: ev.text }); setActing(null); }
        break;
      case 'faint': upd(ev.side, ev.pos, d => d && { ...d, hp: 0, fainted: true }); if (!fast) setMsg({ text: ev.text, tone: ev.side ? 'good' : 'bad' }); break;
      case 'switch':
        upd(ev.side, ev.pos, () => ({ species: ev.species, hp: ev.hp, status: ev.status, fainted: false }));
        if (ev.side === 1) setSeen(s => (s.includes(ev.species) ? s : [...s, ev.species]));
        if (!fast) setMsg({ text: ev.text });
        break;
      case 'species': upd(ev.side, ev.pos, d => d && { ...d, species: ev.species }); if (!fast) setHits(h => ({ ...h, ['m' + key(ev.side, ev.pos)]: (h['m' + key(ev.side, ev.pos)] || 0) + 1 })); break;
      case 'status': upd(ev.side, ev.pos, d => d && { ...d, status: ev.status }); if (!fast) setMsg({ text: ev.text }); break;
      case 'reveal': setReveal(R => {
        const r = R[ev.name] || { moves: [] };
        const n = { ...r, moves: [...r.moves] };
        if (ev.what === 'move' && !n.moves.includes(ev.value)) n.moves.push(ev.value);
        if (ev.what === 'item') n.item = ev.value;
        if (ev.what === 'ability') n.ability = ev.value;
        return { ...R, [ev.name]: n };
      }); break;
    }
  }

  const submit = async (choice: string) => {
    setWaiting(true); setErr(null); setHint(null);
    setMsg({ text: 'Waiting for the AI…' });
    try {
      const v = await api.post<BView>(`/api/battle/${view.sid}/choose`, { choice });
      setWaiting(false); setNonce(n => n + 1);
      if (!v.ok) { setErr(v.error || 'invalid choice'); setView(v); setMsg({ text: 'That choice was not allowed. Try again.' }); return; }
      const { evs, rows: r } = parse(v.log);
      setRows(x => [...x, ...r]);
      await play(evs, v);
      setView(v);
    } catch (e: any) { setWaiting(false); setErr(String(e.message || e)); }
  };

  const askHint = async () => {
    setHinting(true);
    try {
      const r = await api.post<{ hint: string | null }>(`/api/battle/${view.sid}/hint`, {});
      if (r.hint) setHint({ text: describeChoice(r.hint, view), values: r.hint.startsWith('team') ? [r.hint] : r.hint.split(', ') });
    } catch (e: any) { setErr(String(e.message || e)); }
    setHinting(false);
  };

  // space = skip animation, H = hint, L = log
  useEffect(() => {
    const f = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement)?.tagName === 'INPUT' || (e.target as HTMLElement)?.tagName === 'TEXTAREA') return;
      if (e.key === ' ' && playing) { skip.current = true; e.preventDefault(); }
      if ((e.key === 'h' || e.key === 'H') && !playing && !waiting && view.request) askHint();
      if (e.key === 'l' || e.key === 'L') setShowLog(s => !s);
    };
    window.addEventListener('keydown', f); return () => window.removeEventListener('keydown', f);
  }, [playing, waiting, view]);

  const busy = playing || waiting;
  const req = !busy && !view.ended ? view.request : null;
  const fieldChips = [
    view.field.weather && `${view.field.weather}${view.field.weatherTurns ? ` · ${view.field.weatherTurns}` : ''}`,
    view.field.terrain && `${view.field.terrain.replace('terrain', ' Terrain')}${view.field.terrainTurns ? ` · ${view.field.terrainTurns}` : ''}`,
    ...Object.entries(view.field.pseudo).filter(([k]) => !/mod$|clause/i.test(k)).map(([k, v]) => `${k}${v ? ` · ${v}` : ''}`),
  ].filter(Boolean) as string[];
  const sideChips = (c: Record<string, number | null>) => Object.entries(c).map(([k, v]) => `${k}${v ? ` ${v}` : ''}`);
  const foeTeam = foePreview.current;

  return (
    <div className="flex flex-col xl:flex-row min-h-screen">
      <div className="flex-1 min-w-0 flex flex-col">
        {/* top bar */}
        <div className="flex flex-wrap items-center gap-2 px-4 py-2 border-b border-line bg-panel">
          <Button kind="quiet" size="sm" onClick={onExit}><IconBack /> Leave</Button>
          <div className="font-bold">Turn {view.turn || '–'}</div>
          <div className="text-mute text-sm">vs {LEVELS.find(l => l.value === level)?.label.split(':')[0]} AI</div>
          <div className="flex-1" />
          <span className="text-[12px] text-dim hidden md:inline">Space skip · H hint · L log</span>
          <Segmented value={speed} onChange={setSpeed} options={SPEEDS} />
          <Button kind="quiet" size="sm" onClick={() => setShowLog(s => !s)} title="Battle log (L)"><IconLog /></Button>
        </div>

        {/* arena */}
        <div className="relative flex-1 min-h-[420px] max-h-[62vh] overflow-hidden select-none bg-[radial-gradient(130%_90%_at_50%_0%,#24303d_0%,#141920_60%,#0e1116_100%)]"
          onClick={() => { if (playing) skip.current = true; }}>
          {/* platforms */}
          <div className="absolute right-[8%] top-[30%] w-[44%] h-[14%] rounded-[50%] bg-[radial-gradient(closest-side,#2e3a47,transparent)]" />
          <div className="absolute left-[4%] bottom-[2%] w-[52%] h-[16%] rounded-[50%] bg-[radial-gradient(closest-side,#2e3a47,transparent)]" />
          {/* field + side conditions */}
          <div className="absolute top-3 left-3 flex flex-col gap-1.5 items-start z-10">
            {fieldChips.map(c => <span key={c} className="text-[12px] font-semibold bg-black/45 backdrop-blur rounded-full px-2.5 py-1">{c}</span>)}
          </div>
          <div className="absolute top-3 right-3 flex flex-col gap-1 items-end z-10">{sideChips(view.foe.conditions).map(c => <span key={c} className="text-[12px] bg-[#3a1d1d]/80 text-[#ffb3ad] rounded-full px-2.5 py-0.5">{c}</span>)}</div>
          <div className="absolute bottom-24 left-3 flex flex-col gap-1 z-10">{sideChips(view.me.conditions).map(c => <span key={c} className="text-[12px] bg-[#16301f]/80 text-[#9de3b9] rounded-full px-2.5 py-0.5">{c}</span>)}</div>

          {/* foe actives */}
          {[0, 1].map(i => (
            <div key={'f' + i} className="absolute" style={{ right: i === 0 ? '30%' : '8%', top: i === 0 ? '4%' : '9%' }}>
              <Mon d={disp[1][i]} foe hit={hits['1' + i] || 0} mega={hits['m1' + i] || 0} acting={acting === '1' + i}
                onClick={() => disp[1][i] && setInspect(disp[1][i]!.species)} boosts={!busy ? view.foe.active[i]?.boosts : undefined} />
            </div>
          ))}
          {/* my actives */}
          {[0, 1].map(i => (
            <div key={'m' + i} className="absolute" style={{ left: i === 0 ? '5%' : '28%', bottom: i === 0 ? '5%' : '9%' }}>
              <Mon d={disp[0][i]} hit={hits['0' + i] || 0} mega={hits['m0' + i] || 0} acting={acting === '0' + i} boosts={!busy ? view.me.active[i]?.boosts : undefined} />
            </div>
          ))}

          <AnimatePresence>
            {turnBanner !== null && (
              <motion.div key={turnBanner} initial={{ opacity: 0, scale: 0.8 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.18 }}
                className="absolute inset-0 grid place-items-center pointer-events-none z-20">
                <div className="text-[54px] font-extrabold tracking-tight text-white/90 drop-shadow-[0_4px_24px_rgba(0,0,0,.7)]">Turn {turnBanner}</div>
              </motion.div>
            )}
          </AnimatePresence>

          {/* message box */}
          <div className="absolute left-3 right-3 bottom-3 z-20 pointer-events-none">
            <AnimatePresence mode="wait">
              {(msg || waiting) && (
                <motion.div key={waiting ? 'wait' : msg?.text} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={{ duration: 0.12 }}
                  className={cx('ml-auto max-w-[640px] rounded-2xl px-4 py-3 text-[17px] font-medium bg-black/70 backdrop-blur border',
                    msg?.tone === 'good' ? 'border-good/50' : msg?.tone === 'bad' ? 'border-bad/50' : 'border-white/10')}>
                  {waiting ? <Thinking label="The AI is choosing" /> : msg?.text}
                </motion.div>
              )}
            </AnimatePresence>
          </div>

          {view.ended && !playing && <EndOverlay winner={view.winner} turns={view.turn} onRematch={onRematch} onExit={onExit} onLog={() => setShowLog(true)} />}
          {inspect && <FoeCard species={inspect} mon={[...view.foe.team, ...view.foe.active.filter(Boolean) as BMon[]].find(m => m.species === inspect || m.baseSpecies === inspect)} reveal={reveal} onClose={() => setInspect(null)} />}
        </div>

        {/* benches */}
        <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-2 bg-panel border-y border-line">
          <Bench label="You" mons={view.me.team} />
          <FoeBench mons={foeTeam} seen={seen} now={view.foe.team} onInspect={setInspect} />
        </div>

        {/* controls */}
        <div className="p-4 bg-panel2 flex-1">
          <ErrorBox error={err} />
          {busy && !waiting && <div className="text-mute text-sm py-3">Playing the turn. Click the field or press Space to skip.</div>}
          {req?.kind === 'preview' && <PreviewPicker view={view} pick={req.pick} onSubmit={submit} hint={hint?.values[0]} />}
          {(req?.kind === 'move' || req?.kind === 'switch') && <TurnPicker key={`${view.turn}${req.kind}${nonce}`} req={req} view={view} onSubmit={submit} hint={hint?.values} />}
          {req && (
            <div className="flex flex-wrap items-center gap-3 mt-3">
              <Button size="sm" onClick={askHint} disabled={hinting} title="What would the pro AI do here? (H)"><IconBulb />{hinting ? <Thinking label="Thinking" /> : 'Hint'}</Button>
              {hint && <div className="text-sm"><span className="text-mute">Pro AI would: </span><b>{hint.text}</b>
                <button className="ml-2 text-info cursor-pointer" onClick={() => { const h = hint; setHint(null); submit(h.values.join(', ')); }}>Play it</button></div>}
            </div>
          )}
        </div>
      </div>

      {/* log */}
      <AnimatePresence>
        {showLog && (
          <motion.aside initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: 20 }} transition={{ duration: 0.15 }}
            className="xl:w-[340px] shrink-0 bg-panel border-l border-line flex flex-col max-h-[50vh] xl:max-h-screen xl:sticky xl:top-0">
            <div className="flex items-center justify-between px-4 h-12 border-b border-line"><b>Battle log</b>
              <button aria-label="close log" className="text-mute hover:text-ink cursor-pointer w-9 h-9 grid place-items-center" onClick={() => setShowLog(false)}><IconClose /></button></div>
            <LogView rows={rows} />
          </motion.aside>
        )}
      </AnimatePresence>
    </div>
  );
}

function hpColor(p: number) { return p > 50 ? '#36c47c' : p > 20 ? '#f2b33d' : '#ff5d52'; }

function Mon({ d, foe, hit, mega, acting, onClick, boosts }: { d: Disp; foe?: boolean; hit: number; mega: number; acting: boolean; onClick?: () => void; boosts?: Record<string, number> }) {
  if (!d) return null;
  const sp = spriteIdFromName(d.species);
  const size = foe ? 150 : 175;
  const bs = Object.entries(boosts || {});
  return (
    <div className="flex flex-col items-center" onClick={onClick}>
      <div className={cx('mb-1 w-[200px] rounded-xl bg-black/55 backdrop-blur px-2.5 py-1.5 border border-white/10 transition-opacity', d.fainted && 'opacity-40')}>
        <div className="flex items-center justify-between gap-2 text-[13px] font-semibold">
          <span className="truncate">{d.species}</span>
          {d.status && <span className="text-[10px] font-bold uppercase px-1.5 rounded" style={{ background: STATUS_COLOR[d.status] || '#666' }}>{d.status}</span>}
        </div>
        <div className="h-2 bg-white/10 rounded-full overflow-hidden mt-1">
          <motion.div className="h-full rounded-full" animate={{ width: `${d.hp}%`, background: hpColor(d.hp) }} transition={{ duration: 0.45, ease: 'easeOut' }} />
        </div>
        <div className="flex justify-between text-[11px] text-white/70 mt-0.5"><span>{bs.map(([k, v]) => `${v > 0 ? '+' : ''}${v} ${k}`).join(' ')}</span><span>{Math.round(d.hp)}%</span></div>
      </div>
      <AnimatePresence mode="popLayout">
        <motion.div key={d.species} initial={{ opacity: 0, scale: 0.6, x: foe ? 40 : -40 }}
          animate={d.fainted ? { opacity: 0, y: 40, scale: 0.9 } : { opacity: 1, scale: 1, x: acting ? (foe ? -26 : 26) : 0, y: acting ? (foe ? 14 : -14) : 0 }}
          exit={{ opacity: 0, scale: 0.7 }} transition={{ duration: d.fainted ? 0.6 : 0.22 }}
          className={cx(foe && 'cursor-pointer')}>
          <div key={`h${hit}`} className={hit ? 'shake' : ''}>
            <div key={`m${mega}`} className={cx(hit ? 'flash' : '', mega ? 'flash' : '')}>
              <Sprite sprite={sp} kind={foe ? 'front' : 'back'} size={size} title={d.species} />
            </div>
          </div>
        </motion.div>
      </AnimatePresence>
    </div>
  );
}

function Bench({ label, mons }: { label: string; mons: BMon[] }) {
  return (
    <div className="flex items-center gap-2">
      <span className="text-[12px] text-mute font-semibold w-8">{label}</span>
      {mons.map(m => (
        <div key={m.name} className={cx('flex flex-col items-center w-12', m.fainted && 'opacity-30')} title={`${m.species} ${Math.round((100 * m.hp) / m.maxhp)}%`}>
          <Sprite sprite={spriteIdFromName(m.species)} size={40} dim={m.fainted} />
          <div className="w-10 h-1 bg-white/10 rounded"><div className="h-full rounded" style={{ width: `${(100 * m.hp) / m.maxhp}%`, background: hpColor((100 * m.hp) / m.maxhp) }} /></div>
        </div>
      ))}
    </div>
  );
}

function FoeBench({ mons, seen, now, onInspect }: { mons: BMon[]; seen: string[]; now: BMon[]; onInspect: (s: string) => void }) {
  return (
    <div className="flex items-center gap-2">
      <span className="text-[12px] text-mute font-semibold">AI</span>
      {mons.map(m => {
        const cur = now.find(x => x.name === m.name);
        const wasSeen = seen.some(s => s === m.species || s.startsWith(m.baseSpecies) || (cur && s === cur.species));
        const fainted = wasSeen && cur?.fainted;
        const hp = cur && wasSeen ? (100 * cur.hp) / cur.maxhp : 100;
        return (
          <button key={m.name} onClick={() => onInspect(m.species)} className={cx('flex flex-col items-center w-12 cursor-pointer', fainted && 'opacity-30', !wasSeen && 'opacity-60')}
            title={wasSeen ? `${m.species} ${Math.round(hp)}%` : `${m.species} (not seen yet)`}>
            <Sprite sprite={spriteIdFromName(m.species)} size={40} dim={fainted} />
            <div className="w-10 h-1 bg-white/10 rounded">{wasSeen && <div className="h-full rounded" style={{ width: `${hp}%`, background: hpColor(hp) }} />}</div>
          </button>
        );
      })}
    </div>
  );
}

function FoeCard({ species, mon, reveal, onClose }: { species: string; mon?: BMon; reveal: Reveal; onClose: () => void }) {
  const r = mon ? reveal[mon.name] : undefined;
  return (
    <motion.div initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }} className="absolute left-3 top-3 z-30 w-[290px] bg-panel/95 backdrop-blur border border-line rounded-2xl p-3 shadow-2xl" onClick={e => e.stopPropagation()}>
      <div className="flex items-center gap-2">
        <Sprite sprite={spriteIdFromName(species)} size={56} />
        <div className="flex-1 min-w-0"><b className="block truncate">{species}</b><div className="flex gap-1 mt-0.5">{(mon?.types || []).map(t => <TypeBadge key={t} type={t} small />)}</div></div>
        <button aria-label="close" onClick={onClose} className="w-9 h-9 grid place-items-center text-mute hover:text-ink cursor-pointer"><IconClose /></button>
      </div>
      <div className="text-[13px] mt-2 flex flex-col gap-1">
        <div><span className="text-mute">Item </span><b>{r?.item || '?'}</b></div>
        <div><span className="text-mute">Ability </span><b>{r?.ability || '?'}</b></div>
        <div className="text-mute">Moves seen</div>
        <div className="flex flex-wrap gap-1">{r?.moves.length ? r.moves.map(m => <span key={m} className="bg-raise rounded-md px-1.5 py-0.5">{m}</span>) : <span className="text-dim">none yet</span>}</div>
      </div>
      <div className="text-[11.5px] text-dim mt-2">Only what the battle has revealed, as in a real match.</div>
    </motion.div>
  );
}

function EndOverlay({ winner, turns, onRematch, onExit, onLog }: { winner: BView['winner']; turns: number; onRematch: () => void; onExit: () => void; onLog: () => void }) {
  const win = winner === 'you';
  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="absolute inset-0 z-40 grid place-items-center bg-black/60 backdrop-blur-sm">
      <motion.div initial={{ scale: 0.85, y: 10 }} animate={{ scale: 1, y: 0 }} transition={{ type: 'spring', duration: 0.45 }} className="text-center">
        <div className={cx('text-[64px] sm:text-[84px] font-extrabold leading-none tracking-tight', win ? 'text-good' : winner === 'tie' ? 'text-warn' : 'text-bad')}>
          {win ? 'Victory' : winner === 'tie' ? 'Tie' : 'Defeat'}
        </div>
        <div className="text-mute mt-2">{turns} turns</div>
        <div className="flex gap-3 justify-center mt-6">
          <Button kind="primary" size="lg" onClick={onRematch}><IconRefresh /> Rematch</Button>
          <Button size="lg" onClick={onExit}>New battle</Button>
          <Button size="lg" kind="quiet" onClick={onLog}>Log</Button>
        </div>
      </motion.div>
    </motion.div>
  );
}

function LogView({ rows }: { rows: LogRow[] }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => { ref.current?.scrollTo({ top: ref.current.scrollHeight }); }, [rows.length]);
  const cls: Record<LogRow['kind'], string> = {
    turn: 'mt-3 font-extrabold text-ink border-b border-line pb-0.5', mv: 'mt-1 text-ink', dmg: 'pl-3 text-mute', info: 'pl-3 text-mute italic',
    ko: 'pl-3 text-bad font-semibold', good: 'pl-3 text-good', bad: 'pl-3 text-bad', win: 'mt-3 font-extrabold text-lg',
  };
  return <div ref={ref} className="flex-1 overflow-auto px-4 py-2 text-[13px] leading-snug">{rows.map((r, i) => <div key={i} className={cls[r.kind]}>{r.text}</div>)}</div>;
}

/* ===================================================================== choices */
function describeChoice(text: string, v: BView): string {
  if (text.startsWith('team')) return 'Bring ' + text.slice(5).split('').map(i => v.me.team[+i - 1]?.species).filter(Boolean).join(', ') + ' (first two lead)';
  const req = v.request;
  if (!req || req.kind === 'preview') return text;
  return text.split(', ').map((c, i) => {
    if (c === 'pass') return '';
    const o = req.slots[i]?.options.find(x => x.value === c);
    return optLabel(o, req.slots[i]?.mon) || c;
  }).filter(Boolean).join(' · ');
}
function optLabel(o: Opt | undefined, mon?: string | null) {
  if (!o || o.kind === 'pass') return '';
  if (o.kind === 'switch') return `${mon ? mon + ': ' : ''}switch to ${o.switchTo}`;
  return `${mon ? mon + ': ' : ''}${o.mega ? 'Mega + ' : ''}${o.move}${o.target ? ` → ${o.target}` : ''}`;
}

function PreviewPicker({ view, pick, onSubmit, hint }: { view: BView; pick: number; onSubmit: (c: string) => void; hint?: string }) {
  const [order, setOrder] = useState<number[]>([]);
  const hinted = hint ? hint.slice(5).split('').map(Number) : [];
  const toggle = (i: number) => setOrder(o => (o.includes(i) ? o.filter(x => x !== i) : o.length < pick ? [...o, i] : o));
  useEffect(() => {
    const f = (e: KeyboardEvent) => {
      const n = +e.key; if (n >= 1 && n <= view.me.team.length) toggle(n);
      if (e.key === 'Enter' && order.length === pick) onSubmit('team ' + order.join(''));
      if (e.key === 'Backspace') setOrder(o => o.slice(0, -1));
    };
    window.addEventListener('keydown', f); return () => window.removeEventListener('keydown', f);
  }, [order, pick]);
  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
        <div><b className="text-lg">Team preview</b> <span className="text-mute text-sm">pick {pick}; the first two lead. Keys 1–{view.me.team.length}, Enter to confirm.</span></div>
        <Button kind="primary" disabled={order.length !== pick} onClick={() => onSubmit('team ' + order.join(''))}>Lock in {order.length}/{pick}</Button>
      </div>
      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-2">
        {view.me.team.map((m, idx) => {
          const i = idx + 1, n = order.indexOf(i);
          return (
            <motion.button key={m.name} whileTap={{ scale: 0.97 }} onClick={() => toggle(i)}
              className={cx('relative text-left rounded-2xl border p-2.5 cursor-pointer transition-colors', n >= 0 ? 'bg-raise border-accent' : 'bg-panel border-line hover:border-[#3b4350]', hinted.includes(i) && 'ring-2 ring-warn/70')}>
              {n >= 0 && <span className={cx('absolute top-2 right-2 w-7 h-7 rounded-full grid place-items-center font-extrabold text-sm', n < 2 ? 'bg-accent text-white' : 'bg-ink text-bg')}>{n + 1}</span>}
              <span className="absolute top-2 left-2 text-[11px] text-dim font-bold">{i}</span>
              <Sprite sprite={spriteIdFromName(m.species)} size={72} className="mx-auto" />
              <div className="font-bold text-[14px] truncate">{m.species}</div>
              <div className="flex gap-1 my-1">{m.types.map(t => <TypeBadge key={t} type={t} small />)}</div>
              <div className="text-[11.5px] text-mute truncate">{m.item} · {m.ability}</div>
              <div className="text-[11.5px] text-dim leading-tight mt-0.5">{m.moves?.map(x => x.name).join(' · ')}</div>
              {n >= 0 && <div className={cx('text-[11px] font-bold mt-1', n < 2 ? 'text-accent2' : 'text-mute')}>{n < 2 ? 'LEAD' : 'BACK'}</div>}
            </motion.button>
          );
        })}
      </div>
      <div className="mt-4">
        <div className="text-sm text-mute mb-1.5">Their 6</div>
        <div className="flex flex-wrap gap-2">
          {view.foe.team.map(m => (
            <div key={m.name} className="flex items-center gap-1.5 bg-panel border border-line rounded-xl pr-3">
              <Sprite sprite={spriteIdFromName(m.species)} size={48} /><div><div className="text-[13px] font-semibold">{m.species}</div><div className="flex gap-1">{m.types.map(t => <TypeBadge key={t} type={t} small />)}</div></div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

type Slot = { slot: number; mon: string | null; canMega?: boolean; must?: boolean; options: Opt[] };

function TurnPicker({ req, view, onSubmit, hint }: { req: Exclude<BRequest, { kind: 'preview' }>; view: BView; onSubmit: (c: string) => void; hint?: string[] }) {
  const slots = req.slots as Slot[];
  const auto = (s: Slot) => s.options.length === 1 && s.options[0].kind === 'pass';
  const [picks, setPicks] = useState<(string | null)[]>(() => slots.map(s => (auto(s) ? 'pass' : null)));
  const [mega, setMega] = useState(false);
  const [stage, setStage] = useState<{ move: string } | null>(null);
  const [showSwitch, setShowSwitch] = useState(req.kind === 'switch');
  const cur = picks.findIndex(p => p === null);
  const slot = cur >= 0 ? slots[cur] : null;

  useEffect(() => { if (cur < 0) onSubmit(picks.join(', ')); }, [cur]);
  useEffect(() => { setStage(null); setMega(false); setShowSwitch(req.kind === 'switch'); }, [cur]);

  const megaUsed = picks.some(p => p?.endsWith(' mega'));
  const takenSwitch = picks.filter(p => p?.startsWith('switch')).map(p => p!);
  const choose = (v: string) => setPicks(p => p.map((x, i) => (i === cur ? v : x)));
  const back = () => {
    if (stage) return setStage(null);
    const prev = [...picks.keys()].reverse().find(i => i < (cur < 0 ? picks.length : cur) && !auto(slots[i]));
    if (prev !== undefined) setPicks(p => p.map((x, i) => (i >= prev && !auto(slots[i]) ? null : x)));
  };

  const moveOpts = (slot?.options.filter(o => o.kind === 'move') || []) as MoveOpt[];
  const canMega = !!slot?.canMega && !megaUsed;
  const moveNames = [...new Set(moveOpts.map(o => o.move))];
  const targetsFor = (name: string) => moveOpts.filter(o => o.move === name && o.mega === (canMega && mega));
  const switches = ((slot?.options.filter(o => o.kind === 'switch') || []) as SwitchOpt[]).filter(o => !takenSwitch.includes(o.value));
  const canPass = slot?.options.some(o => o.kind === 'pass');
  const pickMove = (name: string) => {
    const t = targetsFor(name);
    if (t.length === 1) choose(t[0].value); else if (t.length) setStage({ move: name });
  };

  // keyboard
  useEffect(() => {
    const f = (e: KeyboardEvent) => {
      if (!slot) return;
      const n = +e.key;
      if (stage) {
        const t = targetsFor(stage.move);
        if (n >= 1 && n <= t.length) choose(t[n - 1].value);
      } else if (showSwitch) {
        if (n >= 1 && n <= switches.length) choose(switches[n - 1].value);
      } else if (n >= 1 && n <= moveNames.length) pickMove(moveNames[n - 1]);
      if (e.key === 's' || e.key === 'S') setShowSwitch(s => !s);
      if ((e.key === 'm' || e.key === 'M') && canMega) setMega(m => !m);
      if (e.key === 'Escape' || e.key === 'Backspace') back();
    };
    window.addEventListener('keydown', f); return () => window.removeEventListener('keydown', f);
  });

  if (!slot) return <Thinking label="Sending" />;
  const me = view.me.active[slot.slot];
  const foes = view.foe.active;
  const done = picks.map((p, i) => ({ p, s: slots[i] })).filter(x => x.p && x.p !== 'pass' && !auto(x.s));

  return (
    <div>
      <div className="flex flex-wrap items-center gap-3 mb-3">
        <Sprite sprite={spriteIdFromName(slot.mon || me?.species || '')} size={44} />
        <div><b className="text-lg">{req.kind === 'switch' ? `Replace ${slot.mon || 'fainted Pokémon'}` : `What will ${slot.mon} do?`}</b>
          <div className="text-[12px] text-dim">{stage ? 'Pick a target (1–' + targetsFor(stage.move).length + '), Esc to go back' : showSwitch ? 'Keys 1–' + switches.length + ' to switch · S for moves' : 'Keys 1–4 move · S switch' + (canMega ? ' · M mega' : '')}</div></div>
        <div className="flex-1" />
        {done.map(({ p, s }) => <span key={s.slot} className="text-[13px] bg-raise rounded-lg px-2.5 py-1.5">{optLabel(s.options.find(o => o.value === p), s.mon)}</span>)}
        {(done.length > 0 || stage) && <Button size="sm" kind="quiet" onClick={back}><IconBack /> Back</Button>}
        {canMega && req.kind === 'move' && (
          <button onClick={() => setMega(m => !m)} aria-pressed={mega}
            className={cx('h-11 px-4 rounded-xl font-bold border cursor-pointer transition-all', mega ? 'bg-[#8b6cf0] border-[#a993ff] text-white shadow-[0_0_24px_-4px_#8b6cf0]' : 'border-[#8b6cf0]/60 text-[#cdb6ff] hover:bg-[#8b6cf0]/15')}>
            Mega Evolve {mega ? 'ON' : ''}
          </button>
        )}
      </div>

      <AnimatePresence mode="wait">
        {stage ? (
          <motion.div key="targets" initial={{ opacity: 0, x: 10 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0 }} transition={{ duration: 0.12 }} className="grid sm:grid-cols-3 gap-2">
            {targetsFor(stage.move).map((o, i) => {
              const fi = /foe (left|right)/.exec(o.target);
              const foe = fi ? foes[fi[1] === 'left' ? 0 : 1] : null;
              const eff = foe ? effectiveness(o.type, foe.types) : null;
              const hinted = hint?.includes(o.value);
              return (
                <motion.button key={o.value} whileTap={{ scale: 0.97 }} onClick={() => choose(o.value)}
                  className={cx('h-20 rounded-2xl border text-left px-4 cursor-pointer flex items-center gap-3', foe ? 'bg-panel border-line hover:border-accent' : 'bg-panel border-line hover:border-info', hinted && 'ring-2 ring-warn/70')}>
                  <span className="text-dim font-bold">{i + 1}</span>
                  {foe && <Sprite sprite={spriteIdFromName(foe.species)} size={48} />}
                  <div className="min-w-0"><div className="font-bold truncate">{o.target || 'Use it'}</div>
                    {eff !== null && o.category !== 'Status' && <div className={cx('text-[12px] font-semibold', eff > 1 ? 'text-good' : eff === 0 ? 'text-dim' : eff < 1 ? 'text-warn' : 'text-mute')}>{eff === 0 ? 'no effect' : eff > 1 ? `super effective ×${eff}` : eff < 1 ? `resisted ×${eff}` : 'neutral'}</div>}
                  </div>
                </motion.button>
              );
            })}
          </motion.div>
        ) : !showSwitch ? (
          <motion.div key="moves" initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0 }} transition={{ duration: 0.12 }}>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {moveNames.map((name, i) => {
                const o = moveOpts.find(x => x.move === name)!;
                const hinted = hint?.some(h => targetsFor(name).some(t => t.value === h) || moveOpts.some(t => t.move === name && t.value === h));
                return (
                  <motion.button key={name} whileTap={{ scale: 0.97 }} whileHover={{ y: -2 }} onClick={() => pickMove(name)} title={o.desc}
                    className={cx('relative h-[74px] rounded-2xl text-left px-4 cursor-pointer overflow-hidden border border-black/20 shadow-[inset_0_-3px_0_rgba(0,0,0,.25)]', hinted && 'ring-2 ring-warn')}
                    style={{ background: TYPE_COLORS[o.type], color: typeText(o.type) }}>
                    <span className="absolute top-2 right-3 text-[11px] font-bold opacity-70">{i + 1}</span>
                    <div className="font-extrabold text-[18px] leading-tight">{name}</div>
                    <div className="text-[12px] font-semibold opacity-85 flex gap-3 mt-0.5">
                      <span>{o.type}</span><span>{o.category}{o.bp ? ` ${o.bp}` : ''}</span>{o.priority ? <span>prio {o.priority > 0 ? '+' : ''}{o.priority}</span> : null}<span>PP {o.pp}/{o.maxpp}</span>
                    </div>
                  </motion.button>
                );
              })}
            </div>
            <div className="flex flex-wrap gap-2 mt-2">
              {switches.length > 0 && <Button size="sm" onClick={() => setShowSwitch(true)}>Switch (S)</Button>}
              {canPass && <Button size="sm" kind="quiet" onClick={() => choose('pass')}>Pass</Button>}
            </div>
          </motion.div>
        ) : (
          <motion.div key="switch" initial={{ opacity: 0, x: 10 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0 }} transition={{ duration: 0.12 }}>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
              {switches.map((o, i) => {
                const m = view.me.team.find(x => x.species === o.switchTo || x.name === o.switchTo);
                const hp = (100 * o.hp) / o.maxhp;
                return (
                  <motion.button key={o.value} whileTap={{ scale: 0.97 }} onClick={() => choose(o.value)}
                    className={cx('h-20 rounded-2xl bg-panel border border-line hover:border-accent text-left px-3 cursor-pointer flex items-center gap-2', hint?.includes(o.value) && 'ring-2 ring-warn/70')}>
                    <span className="text-dim font-bold">{i + 1}</span>
                    <Sprite sprite={spriteIdFromName(o.switchTo)} size={52} />
                    <div className="min-w-0 flex-1"><div className="font-bold truncate">{o.switchTo}</div>
                      <div className="h-1.5 bg-white/10 rounded mt-1"><div className="h-full rounded" style={{ width: `${hp}%`, background: hpColor(hp) }} /></div>
                      <div className="text-[11px] text-mute mt-0.5">{Math.round(hp)}%{o.status ? ` · ${o.status}` : ''}{m ? ` · ${m.types.join('/')}` : ''}</div></div>
                  </motion.button>
                );
              })}
            </div>
            <div className="flex gap-2 mt-2">
              {req.kind === 'move' && <Button size="sm" onClick={() => setShowSwitch(false)}>Back to moves (S)</Button>}
              {canPass && req.kind === 'switch' && <Button size="sm" kind="quiet" onClick={() => choose('pass')}>Pass</Button>}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

