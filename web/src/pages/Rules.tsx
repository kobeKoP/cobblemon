import type { Meta } from '../lib/api';
import { useResource } from '../lib/hooks';
import { Card, Kpi, Loading, PageHeader } from '../components/ui';

export default function Rules() {
  const { data: meta } = useResource<Meta>('/api/meta');
  const { data: rules } = useResource<{ yaml: string; format: string }>('/api/rules');
  if (!meta || !rules) return <Loading />;
  return (
    <div>
      <PageHeader title={meta.name} sub={<>Everything comes from <code className="text-ink">config/tournaments/{meta.tournament}/rules.yaml</code> and the draftboard CSV next to it. Change those files for a new season; nothing is hardcoded.</>} />
      <div className="grid grid-cols-2 md:grid-cols-4 gap-2 mb-6">
        <Kpi label="Budget" value={`${meta.budget} pts`} />
        <Kpi label="Roster size" value={`${meta.rosterMin}–${meta.rosterMax}`} />
        <Kpi label="Players" value={meta.players} />
        <Kpi label="Format" value={`Bring ${meta.bring}, pick ${meta.pick}`} />
        <Kpi label="Matches" value={`Best of ${meta.bestOf}`} />
        <Kpi label="Level" value={meta.level} />
        <Kpi label="Megas per battle" value={meta.maxMega} />
        <Kpi label="Draftable Pokémon" value={meta.pool} />
      </div>
      {meta.unmapped.length > 0 && <Card className="p-4 mb-4 text-warn text-sm">Not recognised from the CSV: {meta.unmapped.join(', ')}</Card>}
      <Card className="p-5">
        <div className="text-[12px] text-dim mb-2">Engine format: <code>{rules.format}</code></div>
        <pre className="text-[13px] leading-relaxed whitespace-pre-wrap text-mute">{rules.yaml}</pre>
      </Card>
    </div>
  );
}
