// Pokémon presentation helpers: type colours, sprite URLs with fallbacks, formatting.
export const TYPE_COLORS: Record<string, string> = {
  Normal: '#9FA19F', Fire: '#E62829', Water: '#2980EF', Electric: '#FAC000', Grass: '#3FA129', Ice: '#3DCEF3',
  Fighting: '#FF8000', Poison: '#9141CB', Ground: '#915121', Flying: '#81B9EF', Psychic: '#EF4179', Bug: '#91A119',
  Rock: '#AFA981', Ghost: '#704170', Dragon: '#5060E1', Dark: '#624D4E', Steel: '#60A1B8', Fairy: '#EF70EF',
  Stellar: '#40B5A5',
};
export const TYPES = ['Normal', 'Fire', 'Water', 'Electric', 'Grass', 'Ice', 'Fighting', 'Poison', 'Ground', 'Flying',
  'Psychic', 'Bug', 'Rock', 'Ghost', 'Dragon', 'Dark', 'Steel', 'Fairy'];
export const LIGHT_TEXT_TYPES = new Set(['Electric', 'Ice', 'Flying', 'Rock', 'Normal', 'Steel', 'Bug', 'Fairy', 'Grass']);
export const typeText = (t: string) => (LIGHT_TEXT_TYPES.has(t) ? '#15181d' : '#fff');

const S = 'https://play.pokemonshowdown.com/sprites';

export function toId(s: string) { return s.toLowerCase().replace(/[^a-z0-9]/g, ''); }

/** "Floette-Mega" / "Raichu-Mega-Y" -> showdown sprite ids ("floette-mega", "raichu-megay") */
export function spriteIdFromName(species: string): { full: string; base: string } {
  const [base, ...rest] = species.split('-');
  const b = toId(base);
  return { full: rest.length ? `${b}-${toId(rest.join(''))}` : b, base: b };
}

export type SpriteKind = 'home' | 'front' | 'back';

// forms whose HOME sprite is only a placeholder Poké Ball (found by the API, see /api/sprites/missing)
let NO_HOME = new Set<string>();
let spriteVersion = 0;
const listeners = new Set<() => void>();
export function loadSpritePlaceholders() {
  fetch('/api/sprites/missing').then(r => (r.ok ? r.json() : [])).then((ids: string[]) => {
    NO_HOME = new Set(ids); spriteVersion++; listeners.forEach(f => f());
  }).catch(() => {});
}
export const spriteStore = {
  subscribe: (f: () => void) => { listeners.add(f); return () => listeners.delete(f); },
  get: () => spriteVersion,
};
/** Candidate URLs in order; the <Sprite> component walks the list on error. */
export function spriteUrls(ref: { full: string; base: string }, kind: SpriteKind = 'home'): string[] {
  const { full, base } = ref;
  const home = (id: string) => (NO_HOME.has(id) ? [] : [`${S}/home-centered/${id}.png`]);
  if (kind === 'front') return [`${S}/ani/${full}.gif`, ...home(full), `${S}/dex/${full}.png`, `${S}/gen5/${full}.png`, `${S}/ani/${base}.gif`, ...home(base)];
  if (kind === 'back') return [`${S}/ani-back/${full}.gif`, `${S}/gen5-back/${full}.png`, `${S}/ani-back/${base}.gif`, ...home(full), ...home(base)];
  return [...home(full), `${S}/dex/${full}.png`, `${S}/gen5/${full}.png`, ...home(base)];
}
export const itemIcon = (name: string) => `${S}/itemicons/${name.toLowerCase().replace(/ /g, '-').replace(/'/g, '')}.png`;

export const pct = (x: number | null | undefined, d = 0) => (x === null || x === undefined ? '–' : `${(100 * x).toFixed(d)}%`);
export const STAT_LABEL: Record<string, string> = { hp: 'HP', atk: 'Atk', def: 'Def', spa: 'SpA', spd: 'SpD', spe: 'Spe' };
export const STATUS_COLOR: Record<string, string> = { brn: '#E62829', par: '#e0b400', slp: '#8d93a0', psn: '#9141CB', tox: '#6a2c91', frz: '#3DCEF3' };

export const tone = (v: number | null | undefined, good: number, bad: number) =>
  v === null || v === undefined ? 'text-mute' : v >= good ? 'text-good' : v < bad ? 'text-bad' : 'text-warn';

// attacking type -> defending type -> multiplier (only non-1 entries)
const CHART: Record<string, Record<string, number>> = {
  Normal: { Rock: .5, Ghost: 0, Steel: .5 },
  Fire: { Fire: .5, Water: .5, Grass: 2, Ice: 2, Bug: 2, Rock: .5, Dragon: .5, Steel: 2 },
  Water: { Fire: 2, Water: .5, Grass: .5, Ground: 2, Rock: 2, Dragon: .5 },
  Electric: { Water: 2, Electric: .5, Grass: .5, Ground: 0, Flying: 2, Dragon: .5 },
  Grass: { Fire: .5, Water: 2, Grass: .5, Poison: .5, Ground: 2, Flying: .5, Bug: .5, Rock: 2, Dragon: .5, Steel: .5 },
  Ice: { Fire: .5, Water: .5, Grass: 2, Ice: .5, Ground: 2, Flying: 2, Dragon: 2, Steel: .5 },
  Fighting: { Normal: 2, Ice: 2, Poison: .5, Flying: .5, Psychic: .5, Bug: .5, Rock: 2, Ghost: 0, Dark: 2, Steel: 2, Fairy: .5 },
  Poison: { Grass: 2, Poison: .5, Ground: .5, Rock: .5, Ghost: .5, Steel: 0, Fairy: 2 },
  Ground: { Fire: 2, Electric: 2, Grass: .5, Poison: 2, Flying: 0, Bug: .5, Rock: 2, Steel: 2 },
  Flying: { Electric: .5, Grass: 2, Fighting: 2, Bug: 2, Rock: .5, Steel: .5 },
  Psychic: { Fighting: 2, Poison: 2, Psychic: .5, Dark: 0, Steel: .5 },
  Bug: { Fire: .5, Grass: 2, Fighting: .5, Poison: .5, Flying: .5, Psychic: 2, Ghost: .5, Dark: 2, Steel: .5, Fairy: .5 },
  Rock: { Fire: 2, Ice: 2, Fighting: .5, Ground: .5, Flying: 2, Bug: 2, Steel: .5 },
  Ghost: { Normal: 0, Psychic: 2, Ghost: 2, Dark: .5 },
  Dragon: { Dragon: 2, Steel: .5, Fairy: 0 },
  Dark: { Fighting: .5, Psychic: 2, Ghost: 2, Dark: .5, Fairy: .5 },
  Steel: { Fire: .5, Water: .5, Electric: .5, Ice: 2, Rock: 2, Steel: .5, Fairy: 2 },
  Fairy: { Fire: .5, Fighting: 2, Poison: .5, Dragon: 2, Dark: 2, Steel: .5 },
};
/** type multiplier of an attack type against a defender's types (abilities ignored) */
export const effectiveness = (atk: string, def: string[]) => def.reduce((m, t) => m * (CHART[atk]?.[t] ?? 1), 1);
