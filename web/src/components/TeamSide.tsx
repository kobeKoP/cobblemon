import { useEffect, useRef, useState } from 'react';
import { api, type Catalogue, type Entry, type Team } from '../lib/api';
import { Card, cx, inputCls, PokemonPicker, Segmented, Select, Sprite } from './ui';

/** One side of a match: a catalogue team (or your saved roster), hand-picked names, or a pasted team.
 *  Whatever is chosen ends up as `paste` (Showdown export with full sets), which the APIs use. */
export type SideMode = 'catalogue' | 'names' | 'paste';
export type SideCfg = { mode: SideMode; teamId: string; bring: string[]; paste: string; edited: boolean };
export type Checked = { sets: { name: string; sprite: { full: string; base: string } | null; types: string[]; item: string; ability: string; moves: { name: string; type: string }[] }[]; problems: string[]; ok: boolean };

export type SwapNote = { species: string; old: string; new: string; reason: string };
export const MY_ROSTER = '__mine';
export const emptySide = (teamId = ''): SideCfg => ({ mode: 'catalogue', teamId, bring: [], paste: '', edited: false });
export const defaultBring = (t: Team, n = 6) => [...t.core, ...t.roster.filter(x => !t.core.includes(x))].slice(0, n);

/** The saved roster ("Save as my roster" in the Builder / team plan) as a pseudo catalogue team. */
export function useMyRosterTeam(pool: Entry[] | null | undefined): Team | null {
  const [names, setNames] = useState<string[] | null>(null);
  useEffect(() => { api.get<{ names: string[] }>('/api/my-roster').then(r => setNames(r.names)).catch(() => setNames([])); }, []);
  if (!names?.length || !pool) return null;
  const by = new Map(pool.map(e => [e.name, e]));
  return { id: MY_ROSTER, name: 'My saved roster', roster: names, core: [], members: names.map(n => by.get(n)).filter(Boolean) as Entry[], rank: 0 } as unknown as Team;
}

export function TeamSide({ label, cat, cfg, onChange, accent, max = 6, pool, mine, modes = ['catalogue', 'names', 'paste'], namesHint, exclude = [] }: {
  label: string; cat: Catalogue; cfg: SideCfg; onChange: (c: SideCfg) => void; accent?: boolean;
  max?: number;              // how many to choose from a team (6 = bring 6; more = whole roster)
  pool?: Entry[];            // needed for the 'names' mode
  mine?: Team | null;        // saved roster, listed first in the team select
  modes?: SideMode[]; namesHint?: string; exclude?: string[];
}) {
  const teams = mine ? [mine, ...cat.teams] : cat.teams;
  const team = teams.find(t => t.id === cfg.teamId);
  const [check, setCheck] = useState<Checked | null>(null);
  const [notes, setNotes] = useState<SwapNote[]>([]);
  const [showPaste, setShowPaste] = useState(cfg.edited || cfg.mode === 'paste');
  const sideId = label.replace(/\s/g, '-').toLowerCase();
  const fromNames = cfg.mode !== 'paste';

  // catalogue / names mode: regenerate the paste from the chosen Pokémon (unless the user edited it)
  useEffect(() => {
    if (!fromNames || cfg.edited) return;
    if (!cfg.bring.length) { if (cfg.paste) onChange({ ...cfg, paste: '' }); return; }
    let alive = true;
    api.post<{ paste: string; notes?: SwapNote[] }>('/api/paste/from-names', { names: cfg.bring }).then(r => {
      if (!alive) return;
      setNotes(r.notes || []);
      if (r.paste !== cfg.paste) onChange({ ...cfg, paste: r.paste });
    });
    return () => { alive = false; };
  }, [cfg.mode, cfg.edited, cfg.bring.join()]);
  // validate (debounced)
  useEffect(() => {
    if (!cfg.paste.trim()) { setCheck(null); return; }
    const h = setTimeout(() => api.post<Checked>('/api/paste/check', { text: cfg.paste, max }).then(setCheck).catch(() => {}), 350);
    return () => clearTimeout(h);
  }, [cfg.paste, max]);
  // a team bigger than allowed (e.g. switching from "whole roster" to "pick 4 of 6"): trim
  // the limit changed (pick 4 of 6 <-> whole roster): a prebuilt team takes its default selection again
  const lastMax = useRef(max);
  useEffect(() => {
    if (lastMax.current === max) return;   // not on mount: keep the user's own selection
    lastMax.current = max;
    if (cfg.mode === 'catalogue' && team) onChange({ ...cfg, bring: defaultBring(team, max), edited: false });
    else if (cfg.mode === 'names' && cfg.bring.length > max) onChange({ ...cfg, bring: cfg.bring.slice(0, max), edited: false });
  }, [max]);

  const toggle = (n: string) => {
    const has = cfg.bring.includes(n);
    if (!has && cfg.bring.length >= max) return;
    onChange({ ...cfg, bring: has ? cfg.bring.filter(x => x !== n) : [...cfg.bring, n], edited: false });
  };
  const pickTeam = (teamId: string) => {
    const t = teams.find(x => x.id === teamId)!;
    onChange({ ...cfg, teamId, bring: defaultBring(t, max), edited: false }); setShowPaste(false);
  };
  const allModes: { value: SideMode; label: string }[] = [
    { value: 'catalogue', label: 'Prebuilt team' }, { value: 'names', label: 'Pick Pokémon' }, { value: 'paste', label: 'Paste a team' }];
  const need = Math.min(max, team?.roster.length ?? max);
  return (
    <Card className={cx('p-4 flex flex-col gap-3', accent && 'border-accent/40')}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-xl font-bold">{label}</h2>
        <Segmented value={cfg.mode}
          onChange={mode => {
            const next = { ...cfg, mode, edited: mode === 'paste' };
            if (mode === 'catalogue' && team) next.bring = defaultBring(team, max);
            onChange(next); setShowPaste(mode === 'paste');
          }}
          options={allModes.filter(m => modes.includes(m.value) && (m.value !== 'names' || pool))} />
      </div>
      {cfg.mode === 'catalogue' && (
        <>
          <Select id={`${sideId}-team`} value={cfg.teamId} onChange={pickTeam}
            options={[...(team ? [] : [{ value: '', label: 'Choose a team…' }]), ...teams.map(t => ({ value: t.id, label: t.id === MY_ROSTER ? '★ My saved roster' : `#${t.rank} ${t.name}` }))]} />
          {team && (
            <div>
              <div className="text-[13px] text-mute mb-1.5">
                {team.roster.length > max ? <>Choose {max} of {team.roster.length}: </> : <>Using: </>}
                <b className={cfg.bring.length === need ? 'text-good' : 'text-warn'}>{cfg.bring.length}/{need}</b>
                {team.roster.length > max && <span className="text-dim"> · tap to swap</span>}
              </div>
              <div className="flex flex-wrap gap-1.5">
                {team.members.map(m => {
                  const on = cfg.bring.includes(m.name);
                  return (
                    <button key={m.name} onClick={() => toggle(m.name)} aria-pressed={on} title={m.name}
                      className={cx('rounded-xl pl-1 pr-2.5 h-12 flex items-center gap-1 text-[13px] font-semibold border cursor-pointer transition-colors',
                        on ? 'bg-raise border-accent/60 text-ink' : 'border-line text-dim hover:text-mute')}>
                      <Sprite sprite={m.sprite} size={40} dim={!on} />{m.name}
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </>
      )}
      {cfg.mode === 'names' && pool && (
        <>
          <PokemonPicker id={`${sideId}-names`} pool={pool.filter(e => !exclude.includes(e.name) || cfg.bring.includes(e.name))}
            value={cfg.bring} onChange={bring => onChange({ ...cfg, bring: bring.slice(0, max), edited: false })} max={max} />
          <div className="text-[12.5px] text-dim">{namesHint || 'Uses the standard sets from the set library. Edit them below if you know the real sets.'}</div>
        </>
      )}
      {(showPaste || cfg.mode === 'paste') ? (
        <div className="flex flex-col gap-1.5">
          <textarea aria-label={`${label} paste`} value={cfg.paste} spellCheck={false}
            onChange={e => onChange({ ...cfg, paste: e.target.value, edited: true })}
            placeholder={'Showdown / Cobblemon export, e.g.\nFloette-Mega @ Floettite\nAbility: Flower Veil\n...'}
            className={cx(inputCls, 'h-64 py-2 font-mono text-[13px] leading-snug resize-y')} />
          {fromNames && cfg.edited && <button className="text-[13px] text-info self-start cursor-pointer" onClick={() => onChange({ ...cfg, edited: false })}>Reset to the default sets</button>}
        </div>
      ) : cfg.bring.length > 0 && (
        <button className="text-[13px] text-info self-start cursor-pointer min-h-8" onClick={() => setShowPaste(true)}>Edit moves, items and spreads</button>
      )}
      {fromNames && !cfg.edited && notes.length > 0 && (
        <div className="bg-panel2 rounded-lg px-3 py-2 text-[13px] flex flex-col gap-0.5" title="Ladder sets assume the usual partners; moves that need something this team lacks are swapped">
          <div className="font-semibold text-info">Adjusted for this team</div>
          {notes.map((n, i) => n.species
            ? <div key={i}><b>{n.species}</b>: {n.old} → <b>{n.new}</b> <span className="text-dim">({n.reason})</span></div>
            : <div key={i} className="text-warn">{n.reason.charAt(0).toUpperCase() + n.reason.slice(1)}</div>)}
        </div>
      )}
      {check && (
        <div className="flex flex-col gap-1">
          {check.problems.map(p => <div key={p} className="text-[13px] text-warn">{p}</div>)}
          <div className="grid sm:grid-cols-2 gap-1.5">
            {check.sets.map((s, i) => (
              <div key={i} className="flex items-center gap-2 bg-panel2 rounded-lg p-1.5">
                {s.sprite && <Sprite sprite={s.sprite} size={36} />}
                <div className="min-w-0 text-[12px] leading-tight">
                  <div className="font-semibold text-[13px] truncate">{s.name} <span className="text-mute font-normal">@ {s.item || '–'}</span></div>
                  <div className="text-mute truncate">{s.moves.map(m => m.name).join(' · ')}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </Card>
  );
}
