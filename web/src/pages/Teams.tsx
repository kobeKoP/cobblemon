import { motion } from 'framer-motion';
import { useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import type { Catalogue, Team } from '../lib/api';
import { useResource, useStored } from '../lib/hooks';
import { pct, tone } from '../lib/poke';
import { Card, cx, ErrorBox, Loading, PageHeader, Segmented, Sprite, Toggle } from '../components/ui';

export default function Teams() {
  const { data, error, loading } = useResource<Catalogue>('/api/catalogue');
  const [style, setStyle] = useStored<string>('teams.style', 'all');
  const [finalOnly, setFinalOnly] = useStored('teams.final', true);
  const [sort, setSort] = useStored<'rank' | 'field' | 'draft'>('teams.sort', 'rank');
  const nav = useNavigate();

  const styles = useMemo(() => [...new Set((data?.teams || []).map(t => t.style || 'Balance'))].sort(), [data]);
  const shown = useMemo(() => {
    let t = (data?.teams || []).filter(x => (style === 'all' || x.style === style) && (x.finalist || !finalOnly));
    if (sort === 'field') t = [...t].sort((a, b) => (b.field_win ?? -1) - (a.field_win ?? -1));
    if (sort === 'draft') t = [...t].sort((a, b) => (b.draft_expected ?? 0) - (a.draft_expected ?? 0));
    return t;
  }, [data, style, finalOnly, sort]);

  if (loading) return <Loading what="loading teams" />;
  if (error) return <ErrorBox error={error} />;
  if (!data || data.missing || !data.teams.length) {
    return (
      <div className="max-w-xl">
        <PageHeader title="No team catalogue yet" sub="Run the big simulation once (VS Code: Big team simulation) to build and rank the teams." />
      </div>
    );
  }
  const best = data.teams[0];
  return (
    <div>
      <PageHeader title="Choose your team"
        sub={<>{data.screen?.rosters} rosters screened, the top {data.final?.rosters} ranked in a {data.final?.games}-games-per-pairing
          round robin with the <b className="text-ink">{data.final?.agent}</b> AI, then tested against bot-drafted opponents.
          Draftable = members you can expect to get from seat {data.seat}.</>} />

      <Hero team={best} onOpen={() => nav(`/team/${best.id}`)} onBattle={() => nav(`/battle?me=${best.id}`)} />

      <div className="flex flex-wrap items-center gap-3 my-6">
        <div className="flex flex-wrap gap-1.5">
          {['all', ...styles].map(s => (
            <button key={s} onClick={() => setStyle(s)}
              className={cx('h-9 px-3.5 rounded-full text-sm font-semibold border cursor-pointer transition-colors',
                style === s ? 'bg-ink text-bg border-ink' : 'border-line text-mute hover:text-ink')}>
              {s === 'all' ? 'All styles' : s}
            </button>
          ))}
        </div>
        <div className="flex-1" />
        <Toggle id="final-only" checked={finalOnly} onChange={setFinalOnly} label="Finalists only" />
        <Segmented value={sort} onChange={setSort} options={[{ value: 'rank', label: 'Rank' }, { value: 'field', label: 'vs drafted field' }, { value: 'draft', label: 'Draftable' }]} />
      </div>

      <div className="grid gap-4 grid-cols-[repeat(auto-fill,minmax(min(100%,400px),1fr))]">
        {shown.map((t, i) => <TeamCard key={t.id} t={t} i={i} onOpen={() => nav(`/team/${t.id}`)} />)}
      </div>
      {!shown.length && <div className="text-mute py-10 text-center">No team matches these filters.</div>}
    </div>
  );
}

function Hero({ team, onOpen, onBattle }: { team: Team; onOpen: () => void; onBattle: () => void }) {
  const core = team.members.filter(m => team.core.includes(m.name));
  return (
    <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}
      className="relative overflow-hidden rounded-3xl border border-line bg-[radial-gradient(120%_140%_at_85%_0%,#3a1715_0%,#161a21_55%)] p-6 sm:p-8">
      <div className="flex flex-col lg:flex-row gap-6 items-start lg:items-center">
        <div className="flex-1 min-w-0">
          <div className="text-accent2 font-bold text-sm">#1 · strongest in simulation</div>
          <h2 className="text-[32px] sm:text-[44px] font-extrabold leading-[1.05] mt-1">{team.name}</h2>
          <p className="text-mute mt-3 max-w-xl text-[16px]">{team.one_liner}</p>
          <div className="flex flex-wrap gap-6 mt-5">
            <Big label="Elo" value={team.elo?.toFixed(0) ?? '–'} />
            <Big label="vs top teams" value={pct(team.win)} cls={tone(team.win, 0.55, 0.45)} />
            <Big label="vs drafted field" value={pct(team.field_win)} cls={tone(team.field_win, 0.6, 0.5)} />
            <Big label={`draftable (seat ${team.seat})`} value={`${team.draft_expected?.toFixed(1)}/${team.roster.length}`} cls={tone((team.draft_expected ?? 0) / team.roster.length, 0.85, 0.65)} />
          </div>
          <div className="flex flex-wrap gap-3 mt-6">
            <button onClick={onOpen} className="h-12 px-5 rounded-xl bg-accent hover:bg-accent2 font-semibold cursor-pointer">Open team plan</button>
            <button onClick={onBattle} className="h-12 px-5 rounded-xl bg-raise hover:bg-[#303744] border border-line font-semibold cursor-pointer">Battle with it</button>
          </div>
        </div>
        <div className="flex items-end -mb-2 self-center">
          {core.map((m, i) => (
            <motion.div key={m.name} initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 + i * 0.08 }} className={i % 2 ? 'bob' : ''} style={{ animationDelay: `${i * 0.3}s` }}>
              <Sprite sprite={m.sprite} size={i < 2 ? 150 : 120} title={m.name} />
            </motion.div>
          ))}
        </div>
      </div>
    </motion.div>
  );
}

const Big = ({ label, value, cls }: { label: string; value: string; cls?: string }) => (
  <div><div className={cx('text-[28px] font-extrabold leading-none', cls)}>{value}</div><div className="text-[12px] text-mute mt-1">{label}</div></div>
);

function TeamCard({ t, i, onOpen }: { t: Team; i: number; onOpen: () => void }) {
  const core = t.members.filter(m => t.core.includes(m.name));
  const rest = t.members.filter(m => !t.core.includes(m.name));
  const n = t.roster.length;
  return (
    <motion.button onClick={onOpen} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: Math.min(i, 12) * 0.03 }}
      whileHover={{ y: -3 }} whileTap={{ scale: 0.985 }}
      className="text-left bg-panel border border-line hover:border-[#3b4350] rounded-2xl p-4 cursor-pointer flex flex-col gap-3">
      <div className="flex items-start gap-3">
        <div className={cx('text-[28px] font-extrabold leading-none w-12 shrink-0', t.finalist ? 'text-accent' : 'text-dim')}>#{t.rank}</div>
        <div className="min-w-0 flex-1">
          <div className="font-bold text-[17px] leading-tight">{t.name}</div>
          <div className="flex flex-wrap items-center gap-2 mt-1">
            <span className="text-[12px] font-semibold px-2 py-0.5 rounded-md bg-[#2a1d36] text-[#cdb6ff]">{t.style}</span>
            <span className="text-[12px] text-mute">{t.points} pts · {n} Pokémon{t.finalist ? '' : ' · screened only'}</span>
          </div>
        </div>
      </div>
      <p className="text-[13.5px] text-mute leading-snug min-h-[38px]">{t.one_liner}</p>
      <div className="flex items-end flex-wrap">
        {core.map(m => <Sprite key={m.name} sprite={m.sprite} size={62} title={m.name} />)}
        <span className="w-2" />
        {rest.map(m => <Sprite key={m.name} sprite={m.sprite} size={36} title={m.name} className="opacity-60" />)}
      </div>
      <div className="grid grid-cols-4 gap-2">
        <Mini label={t.finalist ? 'Elo' : 'Elo (screen)'} value={(t.elo ?? t.screen_elo)?.toFixed(0) ?? '–'} />
        <Mini label="vs top" value={pct(t.win)} cls={tone(t.win, 0.55, 0.45)} />
        <Mini label="vs field" value={pct(t.field_win)} cls={tone(t.field_win, 0.6, 0.5)} />
        <Mini label="draftable" value={t.draft_expected ? `${t.draft_expected.toFixed(1)}/${n}` : '–'} cls={tone((t.draft_expected ?? 0) / n, 0.85, 0.65)} />
      </div>
    </motion.button>
  );
}

const Mini = ({ label, value, cls }: { label: string; value: string; cls?: string }) => (
  <div className="bg-panel2 rounded-lg px-2 py-1.5"><div className={cx('font-bold text-[15px]', cls)}>{value}</div><div className="text-[11px] text-dim">{label}</div></div>
);
