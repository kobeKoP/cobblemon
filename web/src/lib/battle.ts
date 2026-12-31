// Battle view types (sim-core/src/interactive.cjs) and a Showdown-protocol parser that turns
// log lines into animation events + readable log rows.

export type BMon = {
  name: string; species: string; baseSpecies: string; types: string[]; hp: number; maxhp: number; status: string;
  fainted: boolean; active: boolean; position: number; mega: boolean; boosts: Record<string, number>;
  item?: string; ability?: string; moves?: { id: string; name: string; pp: number; maxpp: number }[]; spe?: number;
};
export type BSide = { id: string; name: string; active: (BMon | null)[]; team: BMon[]; conditions: Record<string, number | null> };
export type MoveOpt = { value: string; kind: 'move'; move: string; type: string; category: string; bp: number; pp: number; maxpp: number;
  desc: string; target: string; mega: boolean; priority: number };
export type SwitchOpt = { value: string; kind: 'switch'; switchTo: string; hp: number; maxhp: number; status: string };
export type PassOpt = { value: 'pass'; kind: 'pass' };
export type Opt = MoveOpt | SwitchOpt | PassOpt;
export type BRequest =
  | { kind: 'preview'; pick: number }
  | { kind: 'switch'; slots: { slot: number; must: boolean; mon: string | null; options: Opt[] }[] }
  | { kind: 'move'; slots: { slot: number; mon: string | null; canMega: boolean; options: Opt[] }[] };
export type BView = {
  ok: boolean; error?: string; sid: string; turn: number; ended: boolean; winner: 'you' | 'ai' | 'tie' | null; log: string[];
  request: BRequest | null; me: BSide; foe: BSide;
  field: { weather: string; weatherTurns: number | null; terrain: string; terrainTurns: number | null; pseudo: Record<string, number | null> };
};

export type Disp = { species: string; hp: number; status: string; fainted: boolean } | null; // hp in % (0-100)
export type Ev =
  | { k: 'msg'; text: string; tone?: 'good' | 'bad' | 'info' }
  | { k: 'turn'; n: number }
  | { k: 'move'; side: 0 | 1; pos: number; text: string; target?: [0 | 1, number] | null }
  | { k: 'hp'; side: 0 | 1; pos: number; hp: number; status?: string; dmg: boolean; text?: string }
  | { k: 'faint'; side: 0 | 1; pos: number; text: string }
  | { k: 'switch'; side: 0 | 1; pos: number; species: string; hp: number; status: string; text: string }
  | { k: 'species'; side: 0 | 1; pos: number; species: string; text?: string }
  | { k: 'status'; side: 0 | 1; pos: number; status: string; text: string }
  | { k: 'reveal'; side: 0 | 1; pos: number; name: string; what: 'item' | 'ability' | 'move'; value: string };
export type LogRow = { kind: 'turn' | 'mv' | 'dmg' | 'info' | 'ko' | 'win' | 'good' | 'bad'; text: string };

const STATUS: Record<string, string> = { brn: 'burned', par: 'paralyzed', slp: 'put to sleep', psn: 'poisoned', tox: 'badly poisoned', frz: 'frozen' };
const STAT: Record<string, string> = { atk: 'Attack', def: 'Defense', spa: 'Sp. Atk', spd: 'Sp. Def', spe: 'Speed', accuracy: 'accuracy', evasion: 'evasiveness' };
const WEATHER: Record<string, string> = { RainDance: 'It started to rain!', SunnyDay: 'The sunlight turned harsh!', Sandstorm: 'A sandstorm kicked up!',
  Snowscape: 'It started to snow!', Snow: 'It started to snow!', DesolateLand: 'The sunlight turned extremely harsh!', PrimordialSea: 'A heavy rain began to fall!', none: 'The weather cleared up.' };

export function parseIdent(id: string): { side: 0 | 1; pos: number; name: string } | null {
  const m = /^p([12])([a-d])?: (.*)$/.exec(id || '');
  if (!m) return null;
  return { side: m[1] === '1' ? 0 : 1, pos: m[2] ? m[2].charCodeAt(0) - 97 : -1, name: m[3] };
}
const who = (id: string) => { const p = parseIdent(id); return p ? (p.side === 0 ? p.name : `the opposing ${p.name}`) : id || ''; };
const Who = (id: string) => { const s = who(id); return s.charAt(0).toUpperCase() + s.slice(1); };
export function hpPct(s: string): { hp: number; status: string } {
  const [frac, st] = (s || '').split(' ');
  if (frac === '0' || st === 'fnt') return { hp: 0, status: '' };
  const m = /^(\d+)\/(\d+)$/.exec(frac);
  return { hp: m ? (100 * +m[1]) / +m[2] : 0, status: st && st !== 'fnt' ? st : '' };
}
const from = (a: string[]) => { const f = a.find(x => x.startsWith('[from]')); return f ? f.slice(6).trim() : ''; };
const clean = (s: string) => s.replace(/^(move|ability|item): /, '');

/** Split-aware filter: after |split|pN the next line is exact, the one after is public.
 *  Keep exact info for our own side and the public line (HP in %) for the opponent. */
export function visibleLines(lines: string[], me = 'p1'): string[] {
  const out: string[] = [];
  for (let i = 0; i < lines.length; i++) {
    const l = lines[i];
    if (l.startsWith('|split|')) {
      const side = l.slice(7);
      const secret = lines[i + 1], pub = lines[i + 2];
      if (secret !== undefined) out.push(side === me ? secret : (pub ?? secret));
      i += 2;
      continue;
    }
    out.push(l);
  }
  return out;
}

export function parse(lines: string[]): { evs: Ev[]; rows: LogRow[] } {
  const evs: Ev[] = [], rows: LogRow[] = [];
  const reveal = (id: string, what: 'item' | 'ability' | 'move', value: string) => {
    const p = parseIdent(id); if (p && p.side === 1 && value) evs.push({ k: 'reveal', side: p.side, pos: p.pos, name: p.name, what, value });
  };
  const revealFrom = (id: string, a: string[]) => {
    const f = from(a);
    if (f.startsWith('item: ')) reveal(id, 'item', f.slice(6));
    if (f.startsWith('ability: ')) reveal(id, 'ability', f.slice(9));
  };
  for (const raw of visibleLines(lines)) {
    const parts = raw.split('|').slice(1);
    if (!parts.length) continue;
    const [tag, ...a] = parts;
    const p = parseIdent(a[0]);
    switch (tag) {
      case 'turn': evs.push({ k: 'turn', n: +a[0] }); rows.push({ kind: 'turn', text: `Turn ${a[0]}` }); break;
      case 'move': {
        if (!p) break;
        const t = parseIdent(a[2]);
        const miss = a.includes('[miss]');
        const text = `${Who(a[0])} used ${a[1]}!`;
        evs.push({ k: 'move', side: p.side, pos: p.pos, text, target: t && !(t.side === p.side && t.pos === p.pos) ? [t.side, t.pos] : null });
        reveal(a[0], 'move', a[1]);
        rows.push({ kind: 'mv', text: `${Who(a[0])} used ${a[1]}${t && a[2] !== a[0] && !a.includes('[spread]') ? ` → ${who(a[2])}` : ''}${miss ? ' (missed)' : ''}` });
        break;
      }
      case 'switch': case 'drag': case 'replace': {
        if (!p) break;
        const species = a[1].split(',')[0];
        const { hp, status } = hpPct(a[2]);
        const text = p.side === 0 ? `Go! ${p.name}!` : `The AI sent out ${p.name}!`;
        evs.push({ k: 'switch', side: p.side, pos: p.pos, species, hp, status, text });
        rows.push({ kind: 'info', text: p.side === 0 ? `You sent out ${p.name}` : `The AI sent out ${p.name}` });
        break;
      }
      case 'detailschange': case '-formechange': {
        if (!p) break;
        evs.push({ k: 'species', side: p.side, pos: p.pos, species: a[1].split(',')[0] });
        break;
      }
      case '-mega': {
        if (!p) break;
        const text = `${Who(a[0])} has Mega Evolved into Mega ${a[1]}!`;
        evs.push({ k: 'msg', text, tone: p.side === 0 ? 'good' : 'bad' });
        if (a[2]) reveal(a[0], 'item', a[2]);
        rows.push({ kind: p.side === 0 ? 'good' : 'bad', text });
        break;
      }
      case '-damage': case '-heal': case '-sethp': {
        if (!p) break;
        const { hp, status } = hpPct(a[1]);
        const src = from(a);
        revealFrom(a[0], a);
        const note = src ? clean(src) : '';
        const text = tag === '-heal' ? `${Who(a[0])} restored HP${note ? ` (${note})` : ''}.` : note ? `${Who(a[0])} was hurt by ${note}.` : undefined;
        evs.push({ k: 'hp', side: p.side, pos: p.pos, hp, status, dmg: tag === '-damage', text });
        rows.push({ kind: tag === '-heal' ? (p.side === 0 ? 'good' : 'info') : 'dmg', text: `${Who(a[0])} → ${Math.round(hp)}%${note ? ` (${note})` : ''}` });
        break;
      }
      case 'faint': {
        if (!p) break;
        const text = `${Who(a[0])} fainted!`;
        evs.push({ k: 'faint', side: p.side, pos: p.pos, text });
        rows.push({ kind: 'ko', text });
        break;
      }
      case '-status': {
        if (!p) break;
        const text = `${Who(a[0])} was ${STATUS[a[1]] || a[1]}!`;
        revealFrom(a[0], a);
        evs.push({ k: 'status', side: p.side, pos: p.pos, status: a[1], text });
        rows.push({ kind: 'info', text });
        break;
      }
      case '-curestatus': {
        if (!p) break;
        const text = `${Who(a[0])} is no longer ${STATUS[a[1]] || a[1]}.`;
        evs.push({ k: 'status', side: p.side, pos: p.pos, status: '', text });
        rows.push({ kind: 'info', text });
        break;
      }
      case '-supereffective': msg("It's super effective!", 'info'); break;
      case '-resisted': msg("It's not very effective...", 'info'); break;
      case '-immune': msg(`It doesn't affect ${who(a[0])}...`, 'info'); revealFrom(a[0], a); break;
      case '-crit': msg('A critical hit!', 'info'); break;
      case '-miss': msg(`${Who(a[1] || a[0])} avoided the attack!`, 'info'); break;
      case '-fail': msg('But it failed!', 'info'); break;
      case '-boost': case '-unboost': {
        const n = Math.abs(+a[2] || 1);
        const word = tag === '-boost' ? ['rose', 'rose', 'rose sharply', 'rose drastically'][Math.min(n, 3)] : ['fell', 'fell', 'harshly fell', 'severely fell'][Math.min(n, 3)];
        if (+a[2] === 0) break;
        revealFrom(a[0], a);
        msg(`${Who(a[0])}'s ${STAT[a[1]] || a[1]} ${word}!`, 'info');
        break;
      }
      case '-weather': if (!a.includes('[upkeep]')) { revealFrom(a[2]?.startsWith('[of]') ? a[2].slice(5) : '', a); msg(WEATHER[a[0]] || `Weather: ${a[0]}`, 'info'); } break;
      case '-fieldstart': msg(`${clean(a[0])} started!`, 'info'); break;
      case '-fieldend': msg(`${clean(a[0])} ended.`, 'info'); break;
      case '-sidestart': msg(`${a[0].startsWith('p1') ? 'Your team' : "The AI's team"}: ${clean(a[1])}!`, a[0].startsWith('p1') ? 'good' : 'bad'); break;
      case '-sideend': msg(`${a[0].startsWith('p1') ? 'Your' : "The AI's"} ${clean(a[1])} wore off.`, 'info'); break;
      case '-ability': if (p) { reveal(a[0], 'ability', a[1]); msg(`[${Who(a[0])}'s ${a[1]}]`, 'info'); } break;
      case '-item': if (p) { reveal(a[0], 'item', a[1]); msg(`${Who(a[0])} has ${a[1]}.`, 'info'); } break;
      case '-enditem': if (p) { reveal(a[0], 'item', a[1]); msg(`${Who(a[0])}'s ${a[1]} ${a.some(x => x.includes('[eat]')) ? 'was eaten' : 'was used up'}.`, 'info'); } break;
      case '-activate': if (p && a[1]) { revealFrom(a[0], a); if (a[1].startsWith('ability: ')) reveal(a[0], 'ability', a[1].slice(9)); if (a[1].startsWith('item: ')) reveal(a[0], 'item', a[1].slice(6)); msg(`${Who(a[0])}: ${clean(a[1])}`, 'info'); } break;
      case '-start': if (p && a[1]) msg(`${Who(a[0])}: ${clean(a[1])}`, 'info'); break;
      case '-singleturn': if (p && a[1]) msg(`${Who(a[0])} ${/Protect|Detect|Spiky|King|Baneful|Silk|Burning|Obstruct/.test(a[1]) ? 'protected itself' : `used ${clean(a[1])}`}!`, 'info'); break;
      case 'cant': if (p) msg(`${Who(a[0])} can't move${a[1] ? ` (${clean(a[1])})` : ''}!`, 'info'); break;
      case 'win': rows.push({ kind: 'win', text: `${a[0]} won the battle!` }); break;
      case 'tie': rows.push({ kind: 'win', text: 'The battle ended in a tie.' }); break;
    }
  }
  return { evs, rows };

  function msg(text: string, tone: 'good' | 'bad' | 'info') { evs.push({ k: 'msg', text, tone }); rows.push({ kind: tone === 'info' ? 'info' : tone, text }); }
}

/** base playback durations (ms) at speed 1 */
export const DUR: Record<Ev['k'], number> = { msg: 750, turn: 450, move: 700, hp: 520, faint: 750, switch: 650, species: 800, status: 550, reveal: 0 };

export const fromView = (s: BSide): [Disp, Disp] =>
  [0, 1].map(i => { const m = s.active[i]; return m ? { species: m.species, hp: m.fainted ? 0 : (100 * m.hp) / m.maxhp, status: m.status, fainted: m.fainted } : null; }) as [Disp, Disp];
