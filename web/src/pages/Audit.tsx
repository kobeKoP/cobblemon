import { motion } from 'framer-motion';
import { useResource } from '../lib/hooks';
import { Card, ErrorBox, Kpi, Loading, Markdown, PageHeader, cx } from '../components/ui';

type Puzzle = { id: string; why: string; pass: number; reps: number; err: number };
type AuditData = {
  puzzles: Record<string, Puzzle[]>; speeds: Record<string, number>;
  stability: { names: string[]; agents: string[]; games: number; elo: number[][]; spearman: number; same_top: boolean; top3_overlap: number };
  ladder: { names: string[]; wins: number[][]; games: number[][]; elo: number[] };
};
const LABEL: Record<string, string> = { pro: 'Pro', search: 'Search', lite: 'Lite', lite_v1: 'Lite (v1)', greedy: 'Greedy', random: 'Random' };

export default function Audit() {
  const { data, error, loading } = useResource<{ data: AuditData | null; markdown: string | null }>('/api/audit');
  if (loading) return <Loading />;
  if (error) return <ErrorBox error={error} />;
  const d = data?.data;
  if (!d) return <PageHeader title="AI audit" sub="No audit yet. Run “AI audit (light CPU)” from VS Code." />;
  const order = d.ladder.names.map((n, i) => ({ n, elo: d.ladder.elo[i], i })).sort((a, b) => b.elo - a.elo);
  const maxElo = Math.max(...d.ladder.elo), minElo = Math.min(...d.ladder.elo) - 100;
  const puzzleScore = (a: string) => { const p = d.puzzles[a] || []; const pass = p.reduce((s, x) => s + x.pass, 0), reps = p.reduce((s, x) => s + x.reps, 0); return reps ? pass / reps : 0; };
  const ids = (d.puzzles.pro || Object.values(d.puzzles)[0] || []).map(p => p);
  const agents = Object.keys(d.puzzles);
  const i = (n: string) => d.ladder.names.indexOf(n);
  const h2h = (a: string, b: string) => { const g = d.ladder.games[i(a)][i(b)]; return g ? d.ladder.wins[i(a)][i(b)] / g : null; };
  return (
    <div>
      <PageHeader title="How good is the AI?" sub="The teams are only as good as the simulation, so the battle AI is tested three ways: tactical puzzles with one right answer, a round-robin ladder between AI versions, and whether a cheaper AI ranks teams the same way as the strongest." />
      <div className="grid grid-cols-2 md:grid-cols-4 gap-2 mb-8">
        <Kpi label="Pro AI tactical puzzles" value={`${(100 * puzzleScore('pro')).toFixed(0)}%`} tone="text-good" />
        <Kpi label="Pro vs greedy (game win)" value={`${(100 * (h2h('pro', 'greedy') ?? 0)).toFixed(0)}%`} />
        <Kpi label="Team ranking agreement (Spearman)" value={d.stability.spearman.toFixed(2)} hint="lite vs pro AI ranking the same rosters" />
        <Kpi label="Pro speed" value={`${d.speeds.pro?.toFixed(1)} games/s`} />
      </div>
      <div className="grid lg:grid-cols-2 gap-6">
        <Card className="p-5">
          <h2 className="text-xl font-bold mb-3">Ladder (Elo)</h2>
          <div className="flex flex-col gap-2">
            {order.map(o => (
              <div key={o.n} className="flex items-center gap-3">
                <div className="w-24 font-semibold">{LABEL[o.n] || o.n}</div>
                <div className="flex-1 h-6 bg-raise rounded-lg overflow-hidden">
                  <motion.div initial={{ width: 0 }} animate={{ width: `${(100 * (o.elo - minElo)) / (maxElo - minElo)}%` }} transition={{ duration: 0.6 }} className={cx('h-full rounded-lg', o.n === 'pro' ? 'bg-accent' : 'bg-[#3a414e]')} />
                </div>
                <div className="w-14 text-right font-bold">{o.elo.toFixed(0)}</div>
              </div>
            ))}
          </div>
          <h3 className="font-bold mt-6 mb-2">Head to head (row wins vs column)</h3>
          <div className="overflow-x-auto">
            <table className="text-[13px]">
              <thead><tr><th />{order.map(o => <th key={o.n} className="px-2 py-1 text-mute font-medium">{LABEL[o.n] || o.n}</th>)}</tr></thead>
              <tbody>{order.map(r => (
                <tr key={r.n}><td className="pr-2 font-semibold">{LABEL[r.n] || r.n}</td>
                  {order.map(c => { const v = r.n === c.n ? null : h2h(r.n, c.n); return <td key={c.n} className="px-2 py-1 text-center rounded" style={{ background: v === null ? 'transparent' : `rgba(${v >= 0.5 ? '54,196,124' : '255,93,82'},${Math.abs(v - 0.5) * 1.2})` }}>{v === null ? '' : `${(100 * v).toFixed(0)}%`}</td>; })}
                </tr>))}</tbody>
            </table>
          </div>
        </Card>
        <Card className="p-5">
          <h2 className="text-xl font-bold mb-3">Tactical puzzles</h2>
          <div className="overflow-x-auto">
            <table className="text-[13px] w-full">
              <thead><tr className="text-mute"><th className="text-left font-medium py-1">Situation</th>{agents.map(a => <th key={a} className="font-medium px-1.5">{LABEL[a] || a}</th>)}</tr></thead>
              <tbody>
                {ids.map(p => (
                  <tr key={p.id} className="border-t border-line/60">
                    <td className="py-1.5 pr-2">{p.why}</td>
                    {agents.map(a => { const x = d.puzzles[a].find(y => y.id === p.id); const v = x ? x.pass / x.reps : 0; return <td key={a} className={cx('text-center font-semibold', v >= 0.75 ? 'text-good' : v >= 0.4 ? 'text-warn' : 'text-bad')}>{x ? `${x.pass}/${x.reps}` : ''}</td>; })}
                  </tr>
                ))}
                <tr className="border-t border-line"><td className="py-1.5 font-bold">Total</td>{agents.map(a => <td key={a} className="text-center font-bold">{(100 * puzzleScore(a)).toFixed(0)}%</td>)}</tr>
              </tbody>
            </table>
          </div>
        </Card>
      </div>
      {data?.markdown && <details className="mt-6"><summary className="cursor-pointer text-mute min-h-11 flex items-center">Full audit report</summary><Card className="p-6 mt-2"><Markdown text={data.markdown} /></Card></details>}
    </div>
  );
}
