// Typed access to the FastAPI backend (cobbledraft.api.server).
export type Stats = { hp: number; atk: number; def: number; spa: number; spd: number; spe: number };
export type SpriteRef = { full: string; base: string };
export type Entry = {
  name: string; sid: string; points: number; types: string[]; stats: Stats; bst: number; mega: boolean;
  line: string; sprite: SpriteRef; usage: number; quality: number;
};
export type Move = { id: string; name: string; type: string; category: 'Physical' | 'Special' | 'Status'; bp: number;
  accuracy: number | true; priority: number; desc: string; target?: string };
export type SetCard = Entry & { item: string; itemDesc: string; ability: string; abilityDesc: string; nature: string;
  evs: Record<string, number>; moves: Move[]; roles: string[]; speed: number };
export type Comp = { members: string[]; leads: string[]; score: number; archetypes: string[]; roles: string[];
  sim_win: number | null; sim_ci: [number, number] | null; games: number; per_opp?: Record<string, number> };
export type Team = {
  id: string; name: string; roster: string[]; source: string; style: string; one_liner: string; points: number;
  core: string[]; leads: string[]; archetypes: string[]; screen_elo: number | null; elo: number | null;
  win: number | null; win_ci: [number, number] | null; games: number; rank: number; finalist: boolean;
  vs: Record<string, number>; field_win: number | null; field_ci: [number, number] | null; field_bo5: number | null;
  field_games: number; comps: Comp[]; draft_expected: number | null; draft_all: number | null; seat: number | null;
  members: Entry[];
};
export type Catalogue = { teams: Team[]; missing?: boolean; generated?: string; seat?: number;
  screen?: { agent: string; games: number; rosters: number }; final?: { agent: string; games: number; rosters: number };
  field?: { agent: string; games: number; opponents: number } };
export type TypeRow = { type: string; mult: number[]; weak: number; resist: number; immune: number };
export type Threat = { entry: Entry; score: number; speed: number; outspeeds: number;
  hits: { name: string; frac: number; move: string }[]; answer: { name: string; frac: number; move: string } };
export type Plan = { name: string; plan: string; payoff: string; counters: string[]; members: string[] };
export type Profile = { sheet: SetCard[]; paste: string; typeChart: TypeRow[]; coverageGaps: string[]; threats: Threat[];
  watchOuts: string[]; turnOne: string[]; plans: Plan[]; archetypes: string[] };
export type TeamPlan = Team & Profile & { vsNamed: { id: string; name: string; win: number; bo: number }[] };
export type DraftPlan = { expected: number; all: number; size: number;
  plan: { round: number; pick: number; entry: Entry; available: number; goneNext: number; backups: Entry[] }[] };
export type Meta = { tournament: string; tournaments: string[]; name: string; budget: number; rosterMin: number; rosterMax: number;
  players: number; bring: number; pick: number; bestOf: number; level: number; gameType: string; maxMega: number;
  pool: number; unmapped: string[]; format: string };
export type Job<T = any> = { id: string; kind: string; status: 'running' | 'done' | 'error'; log: string[]; log_len: number;
  result: T | null; error: string | null; progress: [number, number] | null; elapsed: number };

async function req<T>(method: string, url: string, body?: unknown): Promise<T> {
  const r = await fetch(url, {
    method, headers: body !== undefined ? { 'Content-Type': 'application/json' } : undefined,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  if (!r.ok) {
    let msg = `${r.status} ${r.statusText}`;
    try { const j = await r.json(); msg = j.detail || j.error || msg; } catch { /* not json */ }
    throw new Error(msg);
  }
  return r.json();
}

export const api = {
  get: <T,>(url: string) => req<T>('GET', url),
  post: <T,>(url: string, body: unknown) => req<T>('POST', url, body),
  put: <T,>(url: string, body: unknown) => req<T>('PUT', url, body),
  del: <T,>(url: string) => req<T>('DELETE', url),
};

// tiny cache for GETs that rarely change (pool, meta, catalogue) so page switches are instant
const cache = new Map<string, Promise<any>>();
export function cached<T>(url: string): Promise<T> {
  if (!cache.has(url)) cache.set(url, api.get<T>(url).catch(e => { cache.delete(url); throw e; }));
  return cache.get(url)!;
}
export function invalidate(prefix: string) {
  for (const k of [...cache.keys()]) if (k.startsWith(prefix)) cache.delete(k);
}
